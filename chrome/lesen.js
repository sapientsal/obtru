// Seiten lesen und darin blättern (Entscheidung 043, Scheiben 2 und 3): nur der Tab, den Obtru selbst geöffnet hat, nur der sichtbare Text,
// und nur auf Websites, die die Person dafür freigegeben hat. Chrome fragt einmal je Website.
const ERLAUBNIS_SEKUNDEN = 75;
let gestopptBis = 0; // nach „Stopp“ auf dem Schild nimmt die Erweiterung kurz keine Schritte an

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

/** Der Obtru-Tab, fertig geladen, auf einer https-Seite. Fehler: keine_seite, gestoppt. */
async function bereiterTab(tab) {
  if (Date.now() < gestopptBis) throw new Error("gestoppt");
  if (!tab) throw new Error("keine_seite");
  const fertig = await warteAufSeite(tab.id);
  if (!fertig.url || !fertig.url.startsWith("https://")) throw new Error("keine_seite");
  return fertig;
}

async function inSeite(tab, funktion, wert) {
  const [treffer] = await chrome.scripting.executeScript({ target: { tabId: tab.id }, func: funktion, args: [wert] });
  if (!treffer || treffer.result === undefined || treffer.result === null) throw new Error("Die Seite ließ sich nicht lesen");
  if (treffer.result.fehler) throw new Error(treffer.result.fehler);
  return treffer.result;
}

const schild = (tab, text) => chrome.scripting.executeScript({ target: { tabId: tab.id }, func: zeigeHinweis, args: [text] }).catch(() => undefined);

async function lies(adresse, mitStellen, handeln) {
  let tab = await obtruTab();
  if (adresse && (!tab || !gleicheSeite(tab.url || "", adresse))) tab = await oeffne(adresse);
  tab = await bereiterTab(tab);
  if (!(await fragErlaubnis(new URL(tab.url).origin))) throw new Error("keine_erlaubnis");
  await schild(tab, handeln ? "Obtru arbeitet auf dieser Seite." : "Obtru liest diese Seite.");
  return inSeite(tab, seitenarbeit, { art: "lies", stellen: Boolean(mitStellen), handeln: Boolean(handeln) });
}

/** Ein Schritt in der Seite: eine Stelle anklicken, ein Feld ausfüllen, blättern, einem Link folgen, zurückgehen (Scheiben 3 und 4). */
async function schritt(auftrag) {
  let tab = await bereiterTab(await obtruTab());
  if (auftrag.art === "gehe") {
    if (!erlaubt(auftrag.adresse)) throw new Error("Diese Adresse öffne ich nicht");
    await chrome.tabs.update(tab.id, { url: auftrag.adresse });
  } else if (auftrag.art === "zurueck") {
    await chrome.tabs.goBack(tab.id);
  } else {
    if (!(await chrome.permissions.contains({ origins: [new URL(tab.url).origin + "/*"] }))) throw new Error("keine_erlaubnis");
    const was = { klicke: "Obtru klickt: ", tippe: "Obtru füllt aus: " }[auftrag.art];
    await schild(tab, was ? was + String(auftrag.text).slice(0, 40) : "Obtru blättert.");
    await inSeite(tab, seitenarbeit, { art: auftrag.art, stelle: auftrag.stelle, text: auftrag.text, sorte: auftrag.sorte, wert: auftrag.wert, absenden: auftrag.absenden });
  }
  await new Promise((weiter) => setTimeout(weiter, 600));
  tab = await warteAufSeite(tab.id);
}
