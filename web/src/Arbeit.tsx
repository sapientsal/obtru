import { useState } from "react";

type Stand = "fertig" | "laeuft" | "wartet";
export type Arbeitsgang = { titel: string; schritte: { text: string; stand: Stand }[] };
type MeetingStand = { titel: string; art: string; status: string; schritt: string | null };

const WORT: Record<Stand, string> = { fertig: "fertig", laeuft: "läuft …", wartet: "wartet" };

function reihe(texte: string[], laeuft: number): Arbeitsgang["schritte"] {
  return texte.map((text, nr) => ({ text, stand: nr < laeuft ? "fertig" : nr === laeuft ? "laeuft" : "wartet" }));
}

type EntwurfStand = { status: string; schritt: string | null; an_name: string; antwort: boolean };

/** Woran Obtru gerade arbeitet, mit den echten Schritten in ihrer Reihenfolge. */
export function arbeitsgaenge(meetings: MeetingStand[], lernt: boolean, suchtAufgaben: boolean, entwuerfe: EntwurfStand[] = []): Arbeitsgang[] {
  const gaenge: Arbeitsgang[] = [];
  for (const meeting of meetings) {
    if (meeting.status !== "wird_sortiert" || !meeting.schritt) continue;
    const suchen = "Entscheidungen, Aufgaben und Zusagen heraussuchen";
    gaenge.push(meeting.art !== "nacherzaehlt"
      ? { titel: "Wertet das Meeting aus", schritte: reihe(["Aufnahme auswerten und Stimmen trennen", "Ton löschen", suchen, "Zur Freigabe bereitlegen"], meeting.schritt === "stimmen" ? 0 : 2) }
      : { titel: "Sortiert das nacherzählte Meeting", schritte: reihe(["Bericht lesen", suchen, "Zur Freigabe bereitlegen"], 1) });
  }
  for (const entwurf of entwuerfe) {
    if (entwurf.status !== "wird_geschrieben") continue;
    const texte = entwurf.antwort ? ["Mail lesen", "Antwort schreiben", "Zur Freigabe bereitlegen"] : ["Gedächtnis lesen", "Mail schreiben", "Zur Freigabe bereitlegen"];
    gaenge.push({ titel: `Schreibt eine Mail an ${entwurf.an_name || "…"}`, schritte: reihe(texte, entwurf.schritt === "schreiben" ? 1 : 0) });
  }
  if (lernt || suchtAufgaben) {
    gaenge.push({ titel: "Wertet dein letztes Gespräch aus", schritte: [
      { text: "Gedächtnis pflegen", stand: lernt ? "laeuft" : "fertig" },
      { text: "Nach Aufgaben und Zusagen suchen", stand: suchtAufgaben ? "laeuft" : "fertig" },
    ] });
  }
  return gaenge;
}

/** Die Zeile „Obtru arbeitet gerade“. Antippen zeigt die einzelnen Schritte. */
export function Arbeit({ gaenge }: { gaenge: Arbeitsgang[] }) {
  const [offen, setOffen] = useState(false);
  if (gaenge.length === 0) return null;
  return (
    <button className="arbeit" type="button" aria-expanded={offen} onClick={() => setOffen(!offen)}>
      <span className="tippkopf">
        <span className="gold"><span className="punkt an" />OBTRU ARBEITET GERADE</span><span>{offen ? "WENIGER" : "ZUSEHEN"}</span>
      </span>
      {gaenge.map((gang) => (
        <span className="arbeitsgang" key={gang.titel}>
          <span>{gang.titel}</span>
          {offen && (
            <span className="schritte">
              {gang.schritte.map((schritt) => (
                <span className={schritt.stand} key={schritt.text}><span>{schritt.text}</span><span>{WORT[schritt.stand]}</span></span>
              ))}
            </span>
          )}
        </span>
      ))}
    </button>
  );
}
