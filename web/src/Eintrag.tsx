import { useState } from "react";

import { HERKUNFT, vorWann } from "./texte";

export type GedaechtnisEintrag = {
  id: string; art: string; text: string; begruendung: string; herkunft: string; status: string;
  erstellt_am: string; geaendert_am: string; von: string | null; aenderbar: boolean;
  gilt_seit?: string; galt_bis?: string | null; bestaetigt_am?: string; quelle?: string; abgeloest?: boolean; wiederherstellbar?: boolean;
};

/** Woher Obtru es weiß und seit wann, etwa „Gespräch vom 28.11.2026 · gilt seit gestern“. */
export function herkunftText(e: Pick<GedaechtnisEintrag, "quelle" | "herkunft" | "von" | "gilt_seit" | "erstellt_am">, jetzt?: Date): string {
  const woher = e.von ? `Von ${e.von}` : e.quelle || (HERKUNFT[e.herkunft] ?? e.herkunft);
  return `${woher} · gilt seit ${vorWann(e.gilt_seit ?? e.erstellt_am, jetzt)}`;
}

type Eigenschaften = {
  eintrag: GedaechtnisEintrag;
  aendere: (id: string, text: string) => Promise<void>;
  loesche: (id: string) => Promise<void>;
  beende?: (id: string) => Promise<void>;
};

/** Ein Eintrag im Gedächtnis: lesen, an Ort und Stelle ändern, löschen. */
export function Eintrag({ eintrag, aendere, loesche, beende }: Eigenschaften) {
  const [bearbeitet, setBearbeitet] = useState(false);
  const [text, setText] = useState(eintrag.text);
  const neu = Date.now() - new Date(eintrag.erstellt_am).getTime() < 24 * 3600 * 1000;

  if (bearbeitet) {
    return (
      <div className="karte">
        <textarea value={text} rows={3} maxLength={600} aria-label="Eintrag ändern" onChange={(e) => setText(e.target.value)} />
        <div className="knopfreihe zwei">
          <button type="button" onClick={() => { setText(eintrag.text); setBearbeitet(false); }}>Abbrechen</button>
          <button className="haupt klein" type="button" disabled={!text.trim()}
            onClick={() => void aendere(eintrag.id, text).then(() => setBearbeitet(false))}>Speichern</button>
        </div>
      </div>
    );
  }

  return (
    <div className={`karte eintrag ${neu ? "neu" : ""}`}>
      <p>{eintrag.text}</p>
      {eintrag.begruendung && <span className="leise">Warum: {eintrag.begruendung}</span>}
      <div className="eintragfuss">
        <span className="leise">
          {neu && <span className="frisch">Neu · </span>}
          {herkunftText(eintrag)}
        </span>
        {eintrag.aenderbar && (
          <span className="eintragknoepfe">
            <button className="schlicht" type="button" onClick={() => setBearbeitet(true)}>Ändern</button>
            {beende && <button className="schlicht" type="button" onClick={() => void beende(eintrag.id)}>Gilt nicht mehr</button>}
            <button className="schlicht" type="button" onClick={() => void loesche(eintrag.id)}>Vergessen</button>
          </span>
        )}
      </div>
    </div>
  );
}
