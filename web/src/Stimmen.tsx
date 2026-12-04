import { useRef, useState } from "react";

import { frage } from "./server";

type BibStimme = {
  id: string; besitzer: string; name: string; geschlecht: string; alter: string;
  beschreibung: string; hoerprobe: string | null; frei: boolean; schon_da: boolean;
};
const GESCHLECHT: Record<string, string> = { female: "weiblich", male: "männlich", neutral: "neutral" };

/** Deutsche Stimmen suchen, anhören und ins Konto übernehmen. */
export function Stimmen({ schluessel, uebernommen }: { schluessel: string; uebernommen: (id: string, name: string) => void }) {
  const [offen, setOffen] = useState(false);
  const [suche, setSuche] = useState("");
  const [stimmen, setStimmen] = useState<BibStimme[]>([]);
  const [meldung, setMeldung] = useState("");
  const [spielt, setSpielt] = useState("");
  const ton = useRef<HTMLAudioElement | null>(null);

  async function lade() {
    setMeldung("Suche …");
    try {
      const antwort = await frage<{ stimmen: BibStimme[] }>(
        `/sprache/stimmen/bibliothek?suche=${encodeURIComponent(suche)}`, { schluessel });
      setStimmen(antwort.stimmen);
      setMeldung(antwort.stimmen.length ? "" : "Nichts gefunden.");
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
  }

  function hoere(stimme: BibStimme) {
    ton.current?.pause();
    if (spielt === stimme.id || !stimme.hoerprobe) return setSpielt("");
    ton.current = new Audio(stimme.hoerprobe);
    ton.current.onended = () => setSpielt("");
    void ton.current.play();
    setSpielt(stimme.id);
  }

  async function nimm(stimme: BibStimme) {
    setMeldung("");
    try {
      const antwort = await frage<{ id: string }>("/sprache/stimmen/uebernehmen", {
        methode: "POST", daten: { besitzer: stimme.besitzer, id: stimme.id, name: stimme.name }, schluessel,
      });
      uebernommen(antwort.id, stimme.name);
      setMeldung(`„${stimme.name}“ ist übernommen und ausgewählt.`);
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
  }

  if (!offen) {
    return <button type="button" onClick={() => { setOffen(true); void lade(); }}>Deutsche Stimmen suchen</button>;
  }

  return (
    <div className="spalte eng">
      <form className="suchzeile" onSubmit={(e) => { e.preventDefault(); void lade(); }}>
        <input type="search" value={suche} onChange={(e) => setSuche(e.target.value)}
          aria-label="Stimmen durchsuchen" placeholder="z. B. ruhig, tief, freundlich" />
        <button type="submit">Suchen</button>
      </form>
      {meldung && <p className="leise" role="status">{meldung}</p>}
      {stimmen.map((stimme) => (
        <div className="stimme" key={stimme.id}>
          <div>
            <strong>{stimme.name}</strong>
            <span className="leise"> · {GESCHLECHT[stimme.geschlecht] ?? stimme.geschlecht}{stimme.frei ? "" : " · evtl. nur bezahlter Tarif"}</span>
            {stimme.beschreibung && <p className="leise kurz">{stimme.beschreibung}</p>}
          </div>
          <div className="knopfreihe zwei">
            <button type="button" onClick={() => hoere(stimme)} disabled={!stimme.hoerprobe}>
              {spielt === stimme.id ? "Stopp" : "Anhören"}
            </button>
            <button type="button" onClick={() => void nimm(stimme)}>Übernehmen</button>
          </div>
        </div>
      ))}
    </div>
  );
}
