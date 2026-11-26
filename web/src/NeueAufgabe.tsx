import { useState } from "react";

import type { Person, Sende } from "./Aufgabe";
import { plusTage } from "./texte";

type Eigenschaften = { heute: string; personen: Person[]; sende: Sende; sprechen: () => void };

/** Eine Aufgabe tippen. Zugeklappt nur eine Zeile, aufgeklappt Titel, Frist und Person. */
export function NeueAufgabe({ heute, personen, sende, sprechen }: Eigenschaften) {
  const [offen, setOffen] = useState(false);
  const [titel, setTitel] = useState("");
  const [faellig, setFaellig] = useState("");
  const [fuer, setFuer] = useState(personen[0]?.id ?? "");

  if (!offen) {
    return (
      <button className="neu" type="button" onClick={() => setOffen(true)}>
        <svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#F2B544" strokeWidth="2" strokeLinecap="round"><path d="M12 5v14M5 12h14" /></svg>
        <span>Aufgabe tippen oder Obtru sagen</span>
      </button>
    );
  }

  const schliesse = () => { setOffen(false); setTitel(""); setFaellig(""); };
  const speichere = () => {
    if (!titel.trim()) return;
    void sende("/aufgaben", "POST", { titel, faellig_am: faellig || null, fuer: fuer || null }).then(schliesse);
  };
  const tag = (name: string, wert: string) => (
    <button type="button" aria-pressed={faellig === wert} onClick={() => setFaellig(faellig === wert ? "" : wert)}>{name}</button>
  );

  return (
    <form className="karte" onSubmit={(e) => { e.preventDefault(); speichere(); }}>
      <input autoFocus value={titel} maxLength={300} placeholder="Was ist zu tun?" aria-label="Neue Aufgabe" onChange={(e) => setTitel(e.target.value)} />
      <div className="fristwahl">
        {tag("Heute", heute)}
        {tag("Morgen", plusTage(heute, 1))}
        <input type="date" value={faellig} aria-label="Fällig am" onChange={(e) => setFaellig(e.target.value)} />
      </div>
      {personen.length > 1 && (
        <label>Wer erledigt das?<select value={fuer} onChange={(e) => setFuer(e.target.value)}>
          {personen.map((p, nr) => <option key={p.id} value={p.id}>{nr === 0 ? "Ich" : p.name}</option>)}
        </select></label>
      )}
      <div className="knopfreihe zwei">
        <button type="button" onClick={schliesse}>Abbrechen</button>
        <button className="haupt klein" type="submit" disabled={!titel.trim()}>Speichern</button>
      </div>
      <button className="schlicht mittig" type="button" onClick={sprechen}>LIEBER SAGEN</button>
    </form>
  );
}
