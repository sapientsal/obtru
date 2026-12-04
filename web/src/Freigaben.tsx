import { useCallback, useEffect, useState } from "react";

import { type Freigabe, frage, type Werkzeug } from "./server";

type Eigenschaften = { schluessel: string; geaendert?: () => void; art: "offene" | "probe"; nur?: string };

/**
 * Freigaben für Aktionen nach außen.
 * art "offene": die wartenden Freigaben als Karten, für „Braucht dein Ja“ auf der Seite Heute.
 * art "probe": nur der Knopf, der im Demo-Modus eine Probe-Freigabe erzeugt.
 */
export function Freigaben({ schluessel, geaendert, art, nur }: Eigenschaften) {
  const [offene, setOffene] = useState<Freigabe[]>([]);
  const [probe, setProbe] = useState(false);
  const [meldung, setMeldung] = useState("");

  const lade = useCallback(() => {
    frage<Freigabe[]>("/freigaben", { schluessel }).then(setOffene, () => undefined);
  }, [schluessel]);

  useEffect(() => {
    lade();
    if (art !== "probe") return;
    frage<Werkzeug[]>("/werkzeuge", { schluessel }).then(
      (liste) => setProbe(liste.some((werkzeug) => werkzeug.name === "vorlage")),
      () => undefined,
    );
  }, [lade, schluessel, art]);

  async function sende(pfad: string, daten?: unknown) {
    setMeldung("");
    try {
      const antwort = await frage<{ status: string }>(pfad, { methode: "POST", daten, schluessel });
      if (antwort.status === "ausgefuehrt") setMeldung("Freigegeben und ausgeführt.");
      else if (antwort.status === "abgelehnt") setMeldung("Verworfen. Es wurde nichts ausgeführt.");
      else setMeldung("Die Probe-Freigabe liegt jetzt unter Heute bei „Braucht dein Ja“.");
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
    lade();
    geaendert?.();
  }

  if (art === "probe") {
    if (!probe) return null;
    return (
      <>
        <button className="breit" type="button"
          onClick={() => void sende("/werkzeuge/vorlage", { text: `Probe um ${new Date().toLocaleTimeString("de-DE")}` })}>
          Probe-Freigabe erzeugen
        </button>
        {meldung && <p className="leise" role="status">{meldung}</p>}
      </>
    );
  }

  return (
    <>
      {offene.filter((freigabe) => freigabe.werkzeug !== "mail_senden" && freigabe.werkzeug !== "termin_eintragen" && (!nur || freigabe.id === nur)).map((freigabe) => (
        <div className="karte" key={freigabe.id}>
          <span className="tippkopf"><span className="gold">FREIGABE · GEHT NACH AUSSEN</span></span>
          <span>{freigabe.titel}</span>
          <div className="knopfreihe zwei">
            <button type="button" onClick={() => void sende(`/freigaben/${freigabe.id}/nein`)}>Verwerfen</button>
            <button className="haupt klein" type="button" onClick={() => void sende(`/freigaben/${freigabe.id}/ja`)}>Freigeben</button>
          </div>
        </div>
      ))}
      {meldung && <p className="leise" role="status">{meldung}</p>}
    </>
  );
}
