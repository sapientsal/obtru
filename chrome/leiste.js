// Die Seitenleiste: was Obtru im Browser gerade tut, sein Plan, seine Rückfragen und das Feld für neue Aufgaben.
// Ein Ja gibt es nur hier, im Fenster am Symbol, in der App oder im Gespräch, nie in der Website selbst: Dort könnte
// eine Seite die Frage verdecken oder verfälschen. Alles vom Server wird als Text gezeigt, nie als HTML.
const teil = (kennung) => document.getElementById(kennung);
let offen = null; // die Rückfrage, die gerade gezeigt wird

const anServer = (meldung) => chrome.runtime.sendMessage({ art: "an-server", meldung });
const liste = (ziel, eintraege) => ziel.replaceChildren(...eintraege.map((text, stelle) => {
  const zeile = document.createElement("li");
  zeile.textContent = text;
  if (stelle === eintraege.length - 1) zeile.className = "neu";
  return zeile;
}));

const ENDE = { gestoppt: "ANGEHALTEN", abgesagt: "ABGESAGT" };

function zeige(lage) {
  const aufgabe = lage.aufgabe;
  teil("lage").textContent = !lage.gekoppelt ? "Noch nicht verbunden. Öffne Obtru, geh zu Anbindungen und tipp auf „Chrome verbinden“."
    : lage.stand !== "verbunden" ? "Die Verbindung zu Obtru wird aufgebaut …" : "Verbunden. Obtru arbeitet nur im Tab „Obtru“.";
  const laeuft = Boolean(aufgabe) && (aufgabe.stand === "laeuft" || aufgabe.stand === "fragt");
  teil("aufgabe").hidden = !aufgabe;
  teil("unten").hidden = laeuft;
  teil("los").disabled = lage.stand !== "verbunden";
  if (!aufgabe) {
    teil("frage").hidden = teil("ergebnis").hidden = true;
    return;
  }
  teil("auftrag").textContent = aufgabe.text;
  teil("planteil").hidden = aufgabe.plan.length === 0;
  liste(teil("plan"), aufgabe.plan);
  teil("schrittteil").hidden = aufgabe.schritte.length === 0;
  liste(teil("schritte"), aufgabe.schritte);
  teil("laeuft").hidden = teil("stopp").hidden = !laeuft;
  teil("laeuft").textContent = aufgabe.stand === "fragt" ? "Wartet auf deine Antwort." : aufgabe.liest ? "Arbeitet auf " + aufgabe.liest + " …" : "Arbeitet …";
  teil("ergebnis").hidden = laeuft;
  teil("ergebniskopf").textContent = aufgabe.erledigt ? "ERGEBNIS" : ENDE[aufgabe.stand] || "NICHT ERLEDIGT";
  teil("antwort").textContent = aufgabe.antwort;

  const frage = aufgabe.rueckfrage;
  teil("frage").hidden = !frage;
  if (frage && (!offen || offen.id !== frage.id)) {
    offen = frage;
    teil("fragetext").textContent = frage.text;
    teil("auskunft").hidden = frage.art !== "text";
    teil("auskunft").value = "";
    teil("ja").textContent = { ja: "Ja", text: "Antworten", uebergabe: "Erledigt, weiter" }[frage.art];
    teil("nein").textContent = { ja: "Nein", text: "Abbrechen", uebergabe: "Mache ich nicht" }[frage.art];
    teil("immer").checked = false;
    teil("immerzeile").hidden = frage.art !== "ja" || !frage.bereich; // der Server nennt die Website nur, wo „nicht mehr fragen“ möglich ist
    teil("immertext").textContent = "Auf " + frage.bereich + " nicht mehr fragen. Vor Kaufen, Bezahlen, Senden und Löschen fragt Obtru trotzdem immer.";
  }
  if (!frage) offen = null;
}

function antworte(ja) {
  if (!offen) return;
  let wert = ja ? (teil("immer").checked && !teil("immerzeile").hidden ? "ja_immer" : "ja") : "nein";
  if (offen.art === "text") {
    if (ja && !teil("auskunft").value.trim()) return teil("auskunft").focus();
    if (ja) wert = teil("auskunft").value.trim();
    else return anServer({ art: "stopp" }); // ohne die Auskunft geht es nicht weiter
  }
  anServer({ art: "antwort", wert, id: offen.id });
  teil("frage").hidden = true;
}

teil("ja").onclick = () => antworte(true);
teil("nein").onclick = () => antworte(false);
teil("auskunft").onkeydown = (ereignis) => ereignis.key === "Enter" && antworte(true);
teil("stopp").onclick = () => anServer({ art: "stopp" });
teil("los").onclick = () => {
  const text = teil("text").value.trim();
  if (text.length < 3) return teil("text").focus();
  teil("hinweis").hidden = true;
  anServer({ art: "aufgabe", text, adresse: teil("adresse").value.trim() });
  teil("text").value = "";
};

chrome.runtime.onMessage.addListener((meldung) => {
  if (meldung?.art === "lage") zeige(meldung);
  if (meldung?.art === "hinweis") {
    teil("hinweis").hidden = false;
    teil("hinweis").textContent = meldung.text;
  }
});
const frageLage = () => chrome.runtime.sendMessage({ art: "lage?" }, (lage) => lage && zeige(lage));
frageLage();
setInterval(frageLage, 3000);
