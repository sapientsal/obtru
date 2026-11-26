import { useCallback, useEffect, useState } from "react";

import { type Freigabe, frage, type Werkzeug } from "./server";

/** Offene Freigaben mit Ja und Nein. In der Test-Umgebung lässt sich eine Probe erzeugen. */
export function Freigaben({ schluessel, geaendert }: { schluessel: string; geaendert: () => void }) {
  const [offene, setOffene] = useState<Freigabe[]>([]);
  const [probe, setProbe] = useState(false);
  const [meldung, setMeldung] = useState("");

  const lade = useCallback(() => {
    frage<Freigabe[]>("/freigaben", { schluessel }).then(setOffene, () => undefined);
  }, [schluessel]);

  useEffect(() => {
    lade();
    frage<Werkzeug[]>("/werkzeuge", { schluessel }).then(
      (liste) => setProbe(liste.some((werkzeug) => werkzeug.name === "vorlage")),
      () => undefined,
    );
  }, [lade, schluessel]);

  async function sende(pfad: string, daten?: unknown) {
    setMeldung("");
    try {
      const antwort = await frage<{ status: string }>(pfad, { methode: "POST", daten, schluessel });
      if (antwort.status === "ausgefuehrt") setMeldung("Freigegeben und ausgeführt.");
      if (antwort.status === "abgelehnt") setMeldung("Verworfen. Es wurde nichts ausgeführt.");
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
    lade();
    geaendert();
  }

  if (!probe && offene.length === 0) return null;

  return (
    <section className="spalte">
      <h2 className="etikett">FREIGABEN · {offene.length} OFFEN</h2>
      {offene.map((freigabe) => (
        <div className="karte" key={freigabe.id}>
          <span>{freigabe.titel}</span>
          <div className="knopfreihe zwei">
            <button type="button" onClick={() => void sende(`/freigaben/${freigabe.id}/nein`)}>Verwerfen</button>
            <button className="haupt" type="button" onClick={() => void sende(`/freigaben/${freigabe.id}/ja`)}>
              Freigeben
            </button>
          </div>
        </div>
      ))}
      {meldung && <p className="leise" role="status">{meldung}</p>}
      {probe && (
        <button type="button"
          onClick={() => void sende("/werkzeuge/vorlage", { text: `Probe um ${new Date().toLocaleTimeString("de-DE")}` })}>
          Probe-Freigabe erzeugen
        </button>
      )}
    </section>
  );
}
