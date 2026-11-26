import { useState } from "react";

import { HERKUNFT, vorWann } from "./texte";

export type GedaechtnisEintrag = {
  id: string; art: string; text: string; begruendung: string; herkunft: string; status: string;
  erstellt_am: string; geaendert_am: string; von: string | null; aenderbar: boolean;
};

type Eigenschaften = {
  eintrag: GedaechtnisEintrag;
  aendere: (id: string, text: string) => Promise<void>;
  loesche: (id: string) => Promise<void>;
};

/** Ein Eintrag im Gedächtnis: lesen, an Ort und Stelle ändern, löschen. */
export function Eintrag({ eintrag, aendere, loesche }: Eigenschaften) {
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
          {eintrag.von ? `Von ${eintrag.von}` : HERKUNFT[eintrag.herkunft] ?? eintrag.herkunft} · {vorWann(eintrag.erstellt_am)}
        </span>
        {eintrag.aenderbar && (
          <span className="eintragknoepfe">
            <button className="schlicht" type="button" onClick={() => setBearbeitet(true)}>Ändern</button>
            <button className="schlicht" type="button" onClick={() => void loesche(eintrag.id)}>Löschen</button>
          </span>
        )}
      </div>
    </div>
  );
}
