// Seiten lesen (Entscheidung 043, Scheibe 2): nur der Tab, den Obtru selbst geöffnet hat, nur der sichtbare Text,
// und nur auf Websites, die die Person dafür freigegeben hat. Chrome fragt einmal je Website.
const ERLAUBNIS_SEKUNDEN = 75;

/** Der Tab, den Obtru zuletzt geöffnet hat, solange er noch in der Gruppe „Obtru“ liegt. Andere Tabs fasst Obtru nicht an. */
async function obtruTab() {
  const { tab, gruppe } = await chrome.storage.session.get(["tab", "gruppe"]);
  if (tab === undefined) return null;
  try {
    const gefunden = await chrome.tabs.get(tab);
    return gefunden.groupId === gruppe ? gefunden : null;
  } catch {
    return null;
  }
}

async function warteAufSeite(nummer) {
  let tab = await chrome.tabs.get(nummer);
  for (let runde = 0; runde < 30 && tab.status !== "complete"; runde += 1) {
    await new Promise((weiter) => setTimeout(weiter, 500));
    tab = await chrome.tabs.get(nummer);
  }
  await new Promise((weiter) => setTimeout(weiter, 400)); // Seiten, die ihren Inhalt nachladen, bekommen einen Moment
  return chrome.tabs.get(nummer);
}

/** Ob im Tab schon die gewünschte Seite offen ist (gleiche Website ohne „www.“, gleicher Pfad). */
function gleicheSeite(offen, gewollt) {
  try {
    const [a, b] = [new URL(offen), new URL(gewollt)];
    const ohne = (rechner) => rechner.replace(/^www\./, "");
    return ohne(a.hostname) === ohne(b.hostname) && a.pathname.replace(/\/$/, "") === b.pathname.replace(/\/$/, "") && a.search === b.search;
  } catch {
    return false;
  }
}

/** Fragt die Person einmal je Website. Das kleine Fenster braucht es, weil Chrome die Erlaubnis nur nach einem Klick vergibt. */
async function fragErlaubnis(herkunft) {
  const muster = { origins: [herkunft + "/*"] };
  if (await chrome.permissions.contains(muster)) return true;
  const fenster = await chrome.windows.create({
    url: chrome.runtime.getURL("erlaubnis.html") + "?seite=" + encodeURIComponent(herkunft),
    type: "popup", width: 420, height: 380, focused: true,
  });
  return new Promise((fertig) => {
    const zu = async (nummer) => {
      if (nummer !== fenster.id) return;
      chrome.windows.onRemoved.removeListener(zu);
      clearTimeout(uhr);
      fertig(await chrome.permissions.contains(muster));
    };
    const uhr = setTimeout(() => chrome.windows.remove(fenster.id).catch(() => zu(fenster.id)), ERLAUBNIS_SEKUNDEN * 1000);
    chrome.windows.onRemoved.addListener(zu);
  });
}

/** Läuft in der Seite: nur was man sieht. Eingaben in Feldern (auch Passwörter) gehören nicht zum sichtbaren Text. */
function seitentext() {
  return { adresse: location.href, titel: document.title, text: (document.body ? document.body.innerText : "").slice(0, 40000) };
}

async function lies(adresse) {
  let tab = await obtruTab();
  if (adresse && (!tab || !gleicheSeite(tab.url || "", adresse))) tab = await oeffne(adresse);
  if (!tab) throw new Error("keine_seite");
  tab = await warteAufSeite(tab.id);
  if (!tab.url || !tab.url.startsWith("https://")) throw new Error("keine_seite");
  if (!(await fragErlaubnis(new URL(tab.url).origin))) throw new Error("keine_erlaubnis");
  const [treffer] = await chrome.scripting.executeScript({ target: { tabId: tab.id }, func: seitentext });
  if (!treffer || !treffer.result) throw new Error("Die Seite ließ sich nicht lesen");
  return treffer.result;
}
