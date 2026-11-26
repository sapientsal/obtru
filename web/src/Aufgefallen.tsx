import { useCallback, useEffect, useState } from "react";

import { frage } from "./server";

type Hinweis = { id: string; art: string; titel: string; text: string; stichtag: string };
type Eigenschaften = { schluessel: string; besprechen: (frage: string) => void };

/** Was Obtru von sich aus aufgefallen ist. Entsteht jeden Morgen neu, lässt sich besprechen oder wegräumen. */
export function Aufgefallen({ schluessel, besprechen }: Eigenschaften) {
  const [hinweise, setHinweise] = useState<Hinweis[] | null>(null);
  const [schaut, setSchaut] = useState(false);
  const [meldung, setMeldung] = useState("");

  const lade = useCallback(() => {
    frage<{ hinweise: Hinweis[] }>("/hinweise", { schluessel }).then((antwort) => setHinweise(antwort.hinweise), () => setHinweise([]));
  }, [schluessel]);
  useEffect(lade, [lade]);

  async function schauHin() {
    setSchaut(true);
    setMeldung("");
    try {
      const antwort = await frage<{ hinweise: number }>("/hinweise/pruefen", { methode: "POST", schluessel });
      if (antwort.hinweise === 0) setMeldung("Mir fällt gerade nichts auf.");
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
    setSchaut(false);
    lade();
  }

  async function raeumeWeg(id: string) {
    await frage(`/hinweise/${id}/weg`, { methode: "POST", schluessel }).catch(() => undefined);
    lade();
  }

  if (hinweise === null) return null;
  return (
    <section className="spalte eng">
      <div className="kopfzeile niedrig">
        <h2 className="etikett">WAS MIR AUFGEFALLEN IST{hinweise.length > 0 ? ` · ${hinweise.length}` : ""}</h2>
        <button className="schlicht" type="button" disabled={schaut} onClick={() => void schauHin()}>{schaut ? "SCHAUE HIN …" : "NEU HINSCHAUEN"}</button>
      </div>
      {hinweise.map((hinweis) => (
        <div className="karte hinweiskarte" key={hinweis.id}>
          <strong>{hinweis.titel}</strong>
          <span>{hinweis.text}</span>
          <div className="knopfreihe zwei">
            <button type="button" onClick={() => void raeumeWeg(hinweis.id)}>Weg damit</button>
            <button className="haupt klein" type="button"
              onClick={() => besprechen(`Dir ist aufgefallen: „${hinweis.titel}“. Lass uns kurz darüber sprechen.`)}>Besprechen</button>
          </div>
        </div>
      ))}
      {hinweise.length === 0 && <p className="leise">{meldung || "Gerade nichts. Ich schaue jeden Morgen neu hin."}</p>}
      {hinweise.length > 0 && meldung && <p className="leise" role="status">{meldung}</p>}
    </section>
  );
}
