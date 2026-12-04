// Der Hintergrund-Teil der Erweiterung: hält die Verbindung zu Obtru und öffnet Seiten in der Tab-Gruppe „Obtru“.
// Er fasst keine anderen Tabs an. Lesen (lesen.js) geht nur im Obtru-Tab und nur mit Erlaubnis je Website (Entscheidung 043).
importScripts("einstellung.js", "seite.js", "haende.js", "lesen.js");

const WACH = "obtru-wach";
let draht = null;
let herzschlag = null;
let stand = "getrennt"; // getrennt, verbindet, verbunden
let aufgabe = null; // was Obtru gerade im Browser tut, für die Seitenleiste

/** Sagt Seitenleiste und Fenster, wie es steht. Wartet eine Rückfrage, zeigt das Symbol ein Fragezeichen. */
async function meldeLage() {
  const lage = { art: "lage", gekoppelt: Boolean(await schluessel()), stand, aufgabe, app: OBTRU.app };
  chrome.action.setBadgeText({ text: aufgabe?.rueckfrage ? "?" : "" });
  chrome.action.setBadgeBackgroundColor({ color: "#f2b544" });
  chrome.runtime.sendMessage(lage).catch(() => undefined); // niemand hört zu: Leiste und Fenster sind zu
  return lage;
}

const leitungsAdresse = () => OBTRU.server.replace(/^http/, "ws") + "/erweiterung/leitung";
const schluessel = async () => (await chrome.storage.local.get("schluessel")).schluessel || "";

/** Nur normale, verschlüsselte Adressen. Der Server prüft das auch; hier noch einmal, damit nie etwas anderes aufgeht. */
function erlaubt(adresse) {
  try {
    return new URL(adresse).protocol === "https:";
  } catch {
    return false;
  }
}

async function oeffne(adresse) {
  if (!erlaubt(adresse)) throw new Error("Diese Adresse öffne ich nicht");
  const schon = await obtruTab(); // Obtru arbeitet in einem Tab: Gibt es ihn, geht die neue Seite dort auf, statt jedes Mal einen neuen zu öffnen
  if (schon) {
    await chrome.tabs.update(schon.id, { url: adresse, active: true });
    if (schon.windowId !== undefined) await chrome.windows.update(schon.windowId, { focused: true }).catch(() => undefined);
    return chrome.tabs.get(schon.id);
  }
  const tab = await chrome.tabs.create({ url: adresse, active: true });
  const { gruppe } = await chrome.storage.session.get("gruppe");
  let nummer;
  try {
    nummer = await chrome.tabs.group(gruppe === undefined ? { tabIds: tab.id } : { tabIds: tab.id, groupId: gruppe });
  } catch {
    nummer = await chrome.tabs.group({ tabIds: tab.id }); // die alte Gruppe gibt es nicht mehr
  }
  await chrome.tabGroups.update(nummer, { title: "Obtru", color: "green" });
  await chrome.storage.session.set({ gruppe: nummer, tab: tab.id });
  if (tab.windowId !== undefined) await chrome.windows.update(tab.windowId, { focused: true }).catch(() => undefined);
  return tab;
}

async function bearbeite(auftrag) {
  try {
    let ergebnis;
    if (auftrag.art === "oeffne") await oeffne(auftrag.adresse);
    else if (auftrag.art === "lies") ergebnis = await lies(auftrag.adresse, auftrag.stellen, auftrag.handeln, auftrag.sehen);
    else if (auftrag.art === "sichere") ergebnis = await sichere();
    else if (["klicke", "tippe", "blaettere", "gehe", "zurueck"].includes(auftrag.art)) await schritt(auftrag);
    else throw new Error("Das kann diese Version der Erweiterung noch nicht");
    draht?.send(JSON.stringify({ nr: auftrag.nr, ok: true, ergebnis }));
  } catch (grund) {
    draht?.send(JSON.stringify({ nr: auftrag.nr, ok: false, fehler: String(grund?.message || grund).slice(0, 200) }));
  }
}

async function verbinde() {
  if (draht || !(await schluessel())) return;
  stand = "verbindet";
  const neu = new WebSocket(leitungsAdresse());
  draht = neu;
  neu.onopen = async () => neu.send(JSON.stringify({ schluessel: await schluessel() }));
  neu.onmessage = (ereignis) => {
    const meldung = JSON.parse(ereignis.data);
    if (meldung.art === "bereit") {
      stand = "verbunden";
      clearInterval(herzschlag);
      // Der Herzschlag hält die Verbindung und damit die Erweiterung wach.
      herzschlag = setInterval(() => neu.readyState === WebSocket.OPEN && neu.send(JSON.stringify({ art: "ping" })), 20000);
      void meldeLage();
    } else if (meldung.art === "stand") {
      aufgabe = meldung.aufgabe || null;
      if (aufgabe?.stand !== "laeuft") void loeseHaende(); // die Aufgabe ist zu Ende: Obtru lässt den Browser wieder los
      void meldeLage();
    } else if (meldung.art === "hinweis") chrome.runtime.sendMessage({ art: "hinweis", text: String(meldung.text || "") }).catch(() => undefined);
    else if (meldung.nr) void bearbeite(meldung);
  };
  neu.onclose = async (ereignis) => {
    clearInterval(herzschlag);
    if (draht === neu) draht = null;
    stand = "getrennt";
    void meldeLage();
    if (ereignis.code === 4401) await chrome.storage.local.remove("schluessel"); // der Schlüssel gilt nicht mehr: in Obtru neu koppeln
    else setTimeout(() => void verbinde(), 5000);
  };
  neu.onerror = () => neu.close();
}

async function kopple(code) {
  const antwort = await fetch(OBTRU.server + "/erweiterung/koppeln", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ code, name: "Chrome" }),
  });
  if (!antwort.ok) throw new Error((await antwort.json().catch(() => ({}))).detail || "Koppeln hat nicht geklappt");
  await chrome.storage.local.set({ schluessel: (await antwort.json()).schluessel });
  draht?.close();
  draht = null;
  await verbinde();
}

chrome.runtime.onMessage.addListener((meldung, absender, antworte) => {
  if (meldung?.art === "koppeln") {
    // Den Code nimmt die Erweiterung nur von der Obtru-App an.
    if (!absender.url || new URL(absender.url).origin !== OBTRU.app) return antworte({ fehler: "Nur aus Obtru heraus" });
    kopple(String(meldung.code)).then(() => antworte({}), (grund) => antworte({ fehler: String(grund?.message || grund) }));
    return true;
  }
  if (meldung?.art === "stopp") {
    gestopptBis = Date.now() + 15000; // der Knopf auf dem Schild in der Seite
    return false;
  }
  if (meldung?.art === "stand" || meldung?.art === "lage?") {
    meldeLage().then(antworte);
    return true;
  }
  if (meldung?.art === "an-server") {
    // Aufgaben, Antworten und Stopp kommen nur aus den eigenen Seiten der Erweiterung (Leiste, Fenster), nie aus einer Website.
    if (absender.id !== chrome.runtime.id || !String(absender.url || "").startsWith(chrome.runtime.getURL(""))) return false;
    if (draht?.readyState === WebSocket.OPEN) draht.send(JSON.stringify(meldung.meldung));
    return false;
  }
  if (meldung?.art === "trennen") {
    chrome.storage.local.remove("schluessel").then(() => {
      draht?.close();
      antworte({});
    });
    return true;
  }
  return false;
});

chrome.alarms.onAlarm.addListener((wecker) => wecker.name === WACH && void verbinde());
chrome.runtime.onInstalled.addListener(() => chrome.alarms.create(WACH, { periodInMinutes: 1 }));
chrome.runtime.onStartup.addListener(() => chrome.alarms.create(WACH, { periodInMinutes: 1 }));
void verbinde();
