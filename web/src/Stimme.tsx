import { useState } from "react";

import type { Person } from "./Aufgabe";

type Eigenschaften = {
  stimme: string; beispiel: string; personen: Person[];
  benenne: (daten: { name?: string; person?: string }) => Promise<void>;
};

/** Eine noch namenlose Stimme aus dem Meeting: einer Person der Firma zuordnen oder einen Namen geben. */
export function Stimme({ stimme, beispiel, personen, benenne }: Eigenschaften) {
  const [offen, setOffen] = useState(false);
  const [name, setName] = useState("");

  if (!offen) {
    return (
      <button className="karte punktzeile" type="button" onClick={() => setOffen(true)}>
        <span><strong className="gold">{stimme}</strong> <span className="leise">„{beispiel.length > 70 ? `${beispiel.slice(0, 70)} …` : beispiel}“</span></span>
        <span className="leise knapp">Wer ist das?</span>
      </button>
    );
  }
  return (
    <div className="karte">
      <span className="leise"><strong className="gold">{stimme}</strong> sagte: „{beispiel.length > 140 ? `${beispiel.slice(0, 140)} …` : beispiel}“</span>
      <div className="knopfreihe">
        {personen.map((p, nr) => <button key={p.id} type="button" onClick={() => void benenne({ person: p.id })}>{nr === 0 ? "Ich" : p.name}</button>)}
      </div>
      <form className="suchzeile" onSubmit={(e) => { e.preventDefault(); if (name.trim()) void benenne({ name }); }}>
        <input value={name} maxLength={80} placeholder="Anderer Name" aria-label={`Name für ${stimme}`} onChange={(e) => setName(e.target.value)} />
        <button type="submit" disabled={!name.trim()}>Speichern</button>
      </form>
      <button className="schlicht mittig" type="button" onClick={() => setOffen(false)}>ABBRECHEN</button>
    </div>
  );
}
