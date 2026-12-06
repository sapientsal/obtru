import { useState } from "react";

import { frist, tageBis } from "./texte";

export type AufgabenEintrag = {
  id: string; titel: string; art: "aufgabe" | "zusage"; status: "offen" | "erledigt" | "vorschlag"; herkunft: string;
  faellig_am: string | null; erledigt_am: string | null; erstellt_am: string;
  fuer: { id: string; name: string; ich: boolean }; von: string | null; aenderbar: boolean; abhakbar: boolean;
};
export type Person = { id: string; name: string };
export type Sende = (pfad: string, methode: string, daten?: unknown) => Promise<void>;

type Eigenschaften = { aufgabe: AufgabenEintrag; heute: string; personen: Person[]; sende: Sende };

/** Woher eine Aufgabe kommt, in Worten. */
export function herkunftText(aufgabe: AufgabenEintrag): string {
  if (aufgabe.status === "vorschlag") return "Vorschlag von Obtru · aus Gespräch";
  const teile = [];
  if (aufgabe.art === "zusage") teile.push("Zusage");
  if (aufgabe.von) teile.push(`von ${aufgabe.von}`);
  else if (aufgabe.herkunft === "getippt") teile.push("von dir");
  else if (aufgabe.herkunft === "meeting") teile.push("aus Meeting");
  else if (aufgabe.herkunft === "anruf") teile.push("aus Anruf");
  else teile.push(aufgabe.herkunft === "nebenbei" ? "von Obtru · aus Gespräch" : "aus Gespräch");
  return teile.join(" · ");
}

/** Die Frist einer Aufgabe. Eine Zusage ohne Frist zeigt, wie lange sie schon wartet. */
export function fristText(aufgabe: AufgabenEintrag, heute: string): { text: string; dringend: boolean } | null {
  const mitFrist = frist(aufgabe.faellig_am, heute);
  if (mitFrist || aufgabe.art !== "zusage") return mitFrist;
  const tage = -tageBis(aufgabe.erstellt_am, heute);
  return tage >= 1 ? { text: tage === 1 ? "wartet seit gestern" : `wartet seit ${tage} Tagen`, dringend: tage >= 5 } : null;
}

/** Eine Aufgabe: abhaken, antippen zum Ändern, Vorschlag übernehmen oder verwerfen. */
export function Aufgabe({ aufgabe, heute, personen, sende }: Eigenschaften) {
  const [bearbeitet, setBearbeitet] = useState(false);
  const [titel, setTitel] = useState(aufgabe.titel);
  const [faellig, setFaellig] = useState(aufgabe.faellig_am ?? "");
  const [fuer, setFuer] = useState(aufgabe.fuer.id);
  const erledigt = aufgabe.status === "erledigt";
  const vorschlag = aufgabe.status === "vorschlag";
  const wann = erledigt ? null : fristText(aufgabe, heute);
  const pfad = `/aufgaben/${aufgabe.id}`;

  if (bearbeitet) {
    const speichere = () => void sende(pfad, "PATCH", { titel, faellig_am: faellig || null, ...(fuer !== aufgabe.fuer.id ? { fuer } : {}) })
      .then(() => setBearbeitet(false));
    return (
      <div className="karte">
        <textarea value={titel} rows={2} maxLength={300} aria-label="Aufgabe ändern" onChange={(e) => setTitel(e.target.value)} />
        <div className="knopfreihe zwei">
          <label>Fällig am<input type="date" value={faellig} onChange={(e) => setFaellig(e.target.value)} /></label>
          {personen.length > 1 && (
            <label>Wer<select value={fuer} onChange={(e) => setFuer(e.target.value)}>
              {personen.map((p, nr) => <option key={p.id} value={p.id}>{nr === 0 ? "Ich" : p.name}</option>)}
            </select></label>
          )}
        </div>
        <div className="knopfreihe drei">
          <button className="gefahr" type="button" onClick={() => void sende(pfad, "DELETE")}>Löschen</button>
          <button type="button" onClick={() => setBearbeitet(false)}>Abbrechen</button>
          <button className="haupt klein" type="button" disabled={!titel.trim()} onClick={speichere}>Speichern</button>
        </div>
      </div>
    );
  }

  return (
    <div className={`karte aufgabe ${vorschlag ? "vorschlag" : ""} ${erledigt ? "erledigt" : ""}`}>
      <div className="aufgabenzeile">
        <button className="haken" type="button" aria-pressed={erledigt} disabled={!aufgabe.abhakbar}
          aria-label={erledigt ? "Als offen markieren" : "Als erledigt markieren"}
          onClick={() => void sende(pfad, "PATCH", { erledigt: !erledigt })}>
          <span>{erledigt && (
            <svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" strokeWidth="3.5" strokeLinecap="round" strokeLinejoin="round"><path d="M5 12l5 5 9-10" /></svg>
          )}</span>
        </button>
        <button className="aufgabentext" type="button" disabled={!aufgabe.aenderbar || erledigt} onClick={() => setBearbeitet(true)}>
          <span className="titel">{aufgabe.titel}</span>
          <span className="angaben">
            {wann && <span className={wann.dringend ? "dringend" : ""}>{wann.text}</span>}
            <span>{aufgabe.fuer.ich ? "du" : aufgabe.fuer.name}</span>
            <span className={aufgabe.herkunft === "getippt" && !aufgabe.von ? "blass" : "herkunft"}>{herkunftText(aufgabe)}</span>
          </span>
        </button>
      </div>
      {vorschlag && (
        <div className="knopfreihe zwei">
          <button type="button" onClick={() => void sende(`${pfad}/entscheiden`, "POST", { ja: false })}>Verwerfen</button>
          <button className="haupt klein" type="button" onClick={() => void sende(`${pfad}/entscheiden`, "POST", { ja: true })}>Übernehmen</button>
        </div>
      )}
    </div>
  );
}
