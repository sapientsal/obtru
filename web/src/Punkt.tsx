import { useState } from "react";

import type { Person } from "./Aufgabe";
import { frist } from "./texte";

export type MeetingPunkt = {
  id: string; art: "entscheidung" | "aufgabe" | "zusage" | "vorschlag"; text: string; faellig_am: string | null;
  fuer: { id: string; name: string; ich: boolean } | null; fuer_name: string;
};
type Eigenschaften = {
  punkt: MeetingPunkt; heute: string; personen: Person[]; offen: boolean;
  aendere: (id: string, daten: unknown) => Promise<void>; streiche: (id: string) => Promise<void>;
};

/** Wer einen Punkt erledigt, in Worten. */
export function werText(punkt: MeetingPunkt): string {
  if (punkt.fuer) return punkt.fuer.ich ? "du" : punkt.fuer.name.split(" ")[0];
  return punkt.fuer_name || "du";
}

/** Ein Punkt aus einem Meeting. Vor der Freigabe lässt er sich antippen, ändern und streichen. */
export function Punkt({ punkt, heute, personen, offen, aendere, streiche }: Eigenschaften) {
  const [bearbeitet, setBearbeitet] = useState(false);
  const [text, setText] = useState(punkt.text);
  const [faellig, setFaellig] = useState(punkt.faellig_am ?? "");
  const [fuer, setFuer] = useState(punkt.fuer?.id ?? "");
  const mitPerson = punkt.art === "aufgabe" || punkt.art === "zusage";

  if (bearbeitet) {
    const speichere = () => {
      const daten: Record<string, unknown> = { text };
      if (mitPerson) daten.faellig_am = faellig || null;
      if (mitPerson && fuer !== (punkt.fuer?.id ?? "")) daten.fuer = fuer || null;
      void aendere(punkt.id, daten).then(() => setBearbeitet(false));
    };
    return (
      <div className="karte">
        <textarea value={text} rows={2} maxLength={600} aria-label="Punkt ändern" onChange={(e) => setText(e.target.value)} />
        {mitPerson && (
          <div className="knopfreihe zwei">
            <label>Fällig am<input type="date" value={faellig} onChange={(e) => setFaellig(e.target.value)} /></label>
            {personen.length > 1 && (
              <label>Wer<select value={fuer} onChange={(e) => setFuer(e.target.value)}>
                {!punkt.fuer && <option value="">{punkt.fuer_name || "Ich"}</option>}
                {personen.map((p, nr) => <option key={p.id} value={p.id}>{nr === 0 ? "Ich" : p.name}</option>)}
              </select></label>
            )}
          </div>
        )}
        <div className="knopfreihe drei">
          <button className="gefahr" type="button" onClick={() => void streiche(punkt.id)}>Streichen</button>
          <button type="button" onClick={() => setBearbeitet(false)}>Abbrechen</button>
          <button className="haupt klein" type="button" disabled={!text.trim()} onClick={speichere}>Speichern</button>
        </div>
      </div>
    );
  }

  const wann = frist(punkt.faellig_am, heute);
  return (
    <button className={`karte punktzeile ${punkt.art === "vorschlag" ? "vorschlag" : ""}`} type="button" disabled={!offen} onClick={() => setBearbeitet(true)}>
      <span>{punkt.text}{punkt.art === "vorschlag" && <span className="leise"> Noch nicht beschlossen.</span>}</span>
      {mitPerson && <span className="leise knapp">{werText(punkt)}{wann ? ` · ${wann.text.replace(/^bis /, "")}` : ""}</span>}
    </button>
  );
}
