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

async function inSeite(tab, funktion, wert, rahmen) {
  const ziel = rahmen ? { tabId: tab.id, frameIds: [rahmen] } : { tabId: tab.id };
  const [treffer] = await chrome.scripting.executeScript({ target: ziel, func: funktion, args: [wert] });
  if (!treffer || treffer.result === undefined || treffer.result === null) throw new Error("Die Seite ließ sich nicht lesen");
  if (treffer.result.fehler) throw new Error(treffer.result.fehler);
  return treffer.result;
}

const HAUPT_HOECHSTENS = 150; // sind eingebettete Fenster da, bleibt Platz für ihre Stellen
const STELLEN_HOECHSTENS = 220;

/** Liest die Seite samt ihren eingebetteten Fenstern (Entscheidung 046). Die Stellen bekommen Nummern über die ganze Seite;
 *  welche Nummer in welchem Fenster liegt, merkt sich die Erweiterung in „karte“. */
async function liesAlles(tab, mitStellen, handeln) {
  const auftrag = { art: "lies", stellen: Boolean(mitStellen), handeln: Boolean(handeln) };
  const teile = await chrome.scripting.executeScript({ target: { tabId: tab.id, allFrames: true }, func: seitenarbeit, args: [auftrag] }).catch(() => []);
  const haupt = teile.find((teil) => teil.frameId === 0)?.result || (await inSeite(tab, seitenarbeit, auftrag));
  if (haupt.fehler) throw new Error(haupt.fehler);
  const fenster = teile.filter((teil) => teil.frameId !== 0 && teil.result && !teil.result.fehler && teil.result.gross &&
    ((teil.result.stellen || []).length || teil.result.text.trim().length > 40));
  const karte = {};
  const stellen = [];
  const nimm = (liste, rahmen, vorsatz) => {
    for (const stelle of liste || []) {
      if (stellen.length >= STELLEN_HOECHSTENS) return;
      karte[stellen.length + 1] = { rahmen, nr: stelle.nr };
      stellen.push({ ...stelle, nr: stellen.length + 1, wo: vorsatz + stelle.wo });
    }
  };
  nimm(fenster.some((teil) => (teil.result.stellen || []).length) ? (haupt.stellen || []).slice(0, HAUPT_HOECHSTENS) : haupt.stellen, 0, "");
  for (const teil of fenster) nimm(teil.result.stellen, teil.frameId, "eingebettetes Fenster · ");
  await chrome.storage.session.set({ karte });
  const zusatz = fenster.map((teil) => "\n[Eingebettetes Fenster]\n" + teil.result.text.slice(0, 12000)).join("");
  return { ...haupt, text: (haupt.text + zusatz).slice(0, 40000), stellen: mitStellen ? stellen : undefined, gross: undefined };
}

/** Wo eine Nummer der ganzen Seite liegt: in welchem Fenster und mit welcher Nummer dort. */
async function ortDer(nummer) {
  const { karte } = await chrome.storage.session.get("karte");
  const ort = karte && karte[nummer];
  if (!ort) throw new Error("Die Seite hat sich geändert");
  return ort;
}

const schild = (tab, text) => chrome.scripting.executeScript({ target: { tabId: tab.id }, func: zeigeHinweis, args: [text] }).catch(() => undefined);

async function lies(adresse, mitStellen, handeln, sehen) {
  let tab = await obtruTab();
  if (adresse && (!tab || !gleicheSeite(tab.url || "", adresse))) tab = await oeffne(adresse);
  if (!tab && !adresse) tab = await uebernimmOffenenTab();
  tab = await bereiterTab(tab);
  if (!(await fragErlaubnis(new URL(tab.url).origin))) throw new Error("keine_erlaubnis");
  await schild(tab, handeln ? "Obtru arbeitet auf dieser Seite." : "Obtru liest diese Seite.");
  const gelesen = await liesAlles(tab, mitStellen, handeln);
  if (sehen) gelesen.bild = await fotoMitNummern(tab, handeln).catch(() => undefined); // ohne Bild arbeitet Obtru wie bisher weiter
  return gelesen;
}

/** Gibt es noch keinen Obtru-Tab und nennt die Person keine Adresse, meint sie die Seite, die sie gerade offen hat.
 *  Obtru nimmt diesen einen Tab in seine Gruppe. Lesen darf er ihn erst, wenn die Person die Website freigibt (fragErlaubnis). */
async function uebernimmOffenenTab() {
  const [offen] = await chrome.tabs.query({ active: true, lastFocusedWindow: true, windowType: "normal" });
  if (!offen || !String(offen.url || "").startsWith("https://")) return null;
  const { gruppe } = await chrome.storage.session.get("gruppe");
  let nummer;
  try {
    nummer = await chrome.tabs.group(gruppe === undefined ? { tabIds: offen.id } : { tabIds: offen.id, groupId: gruppe });
  } catch {
    nummer = await chrome.tabs.group({ tabIds: offen.id });
  }
  await chrome.tabGroups.update(nummer, { title: "Obtru", color: "green" });
  await chrome.storage.session.set({ gruppe: nummer, tab: offen.id });
  return chrome.tabs.get(offen.id);
}

/** Das Bildschirmfoto für den Arbeitskopf: Die Nummern der Stellen stehen darauf, auch in eingebetteten Fenstern. */
async function fotoMitNummern(tab, handeln) {
  const { karte } = await chrome.storage.session.get("karte");
  const jeFenster = {};
  for (const [nummer, ort] of Object.entries(karte || {})) (jeFenster[ort.rahmen] ||= {})[ort.nr] = Number(nummer);
  const fenster = Object.keys(jeFenster).map(Number);
  for (const rahmen of fenster) await inSeite(tab, seitenarbeit, { art: "markiere", handeln: Boolean(handeln), nummern: jeFenster[rahmen] }, rahmen).catch(() => undefined);
  try {
    return await foto(tab.id);
  } finally {
    for (const rahmen of fenster) await inSeite(tab, seitenarbeit, { art: "entmarkiere" }, rahmen).catch(() => undefined);
  }
}

/** Sichert die Seite im Obtru-Tab als Beleg: als PDF und als Bild (Entscheidung 046). Nur auf freigegebenen Websites. */
async function sichere() {
  const tab = await bereiterTab(await obtruTab());
  if (!(await chrome.permissions.contains({ origins: [new URL(tab.url).origin + "/*"] }))) throw new Error("keine_erlaubnis");
  await chrome.scripting.executeScript({ target: { tabId: tab.id }, func: () => document.getElementById("obtru-hinweis")?.remove() }).catch(() => undefined);
  const pdf = await alsPdf(tab.id).catch(() => "");
  const bild = await foto(tab.id).catch(() => "");
  if (!pdf && !bild) throw new Error("Chrome ließ das Sichern nicht zu");
  await schild(tab, "Obtru hat diese Seite als Beleg gesichert.");
  return { pdf, bild, adresse: tab.url, titel: tab.title || "" };
}

/** Klickt oder tippt mit echter Maus und Tastatur. false: ging so nicht (verdeckt, Auswahlfeld, kein Zugriff), dann nimmt Obtru den alten Weg.
 *  In einem eingebetteten Fenster kennt Obtru die Lage auf dem Bildschirm nicht: Dort wird echt getippt, aber nicht echt geklickt. */
async function mitHaenden(tab, auftrag, ort) {
  try {
    const frage = { stelle: ort.nr, text: auftrag.text };
    const wo = await inSeite(tab, seitenarbeit, { art: "ort", ...frage, leeren: auftrag.art === "tippe" }, ort.rahmen);
    if (auftrag.art === "tippe" ? wo.sorte !== "text" : !wo.frei || ort.rahmen !== 0) return false;
    if (ort.rahmen === 0 && wo.frei) {
      await klickeEcht(tab.id, wo.x, wo.y);
      if (auftrag.art !== "tippe") return true;
      await inSeite(tab, seitenarbeit, { art: "ort", ...frage, leeren: true }); // den alten Inhalt markieren, damit er ersetzt wird
    } else if (ort.rahmen === 0) return false;
    await tippeEcht(tab.id, String(auftrag.wert || ""));
    const angekommen = await inSeite(tab, seitenarbeit, { art: "stimmt", ...frage, wert: String(auftrag.wert || "") }, ort.rahmen);
    if (!angekommen.stimmt) return false;
    if (auftrag.absenden) await drueckeEnter(tab.id);
    return true;
  } catch (grund) {
    if (String(grund?.message || grund) === "Die Seite hat sich geändert") throw grund;
    return false;
  }
}

/** Ein Schritt in der Seite: eine Stelle anklicken, ein Feld ausfüllen, blättern, einem Link folgen, zurückgehen (Scheiben 3 bis 5). */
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
    const ort = auftrag.art === "blaettere" ? { rahmen: 0, nr: 0 } : await ortDer(auftrag.stelle);
    const erledigt = (auftrag.art === "klicke" || auftrag.art === "tippe") && (await mitHaenden(tab, auftrag, ort));
    if (!erledigt) await inSeite(tab, seitenarbeit, { art: auftrag.art, stelle: ort.nr, text: auftrag.text, sorte: auftrag.sorte, wert: auftrag.wert, absenden: auftrag.absenden }, ort.rahmen);
  }
  await new Promise((weiter) => setTimeout(weiter, 600));
  tab = await warteAufSeite(tab.id);
}
