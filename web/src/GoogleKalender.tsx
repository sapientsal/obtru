import { useState } from "react";

import type { Verbindung } from "./Postfach";
import { frage } from "./server";
import { vorKurzem } from "./texte";

type Eigenschaften = { schluessel: string; verbindung: Verbindung | undefined; eingerichtet: boolean; geaendert: () => void };

/** Der eigene Google Kalender: verbinden (Anmeldung bei Google), Stand ansehen, trennen. */
export function GoogleKalender({ schluessel, verbindung, eingerichtet, geaendert }: Eigenschaften) {
  const [meldung, setMeldung] = useState("");
  const [sicher, setSicher] = useState(false);

  async function tue(ablauf: () => Promise<string | void>) {
    setMeldung("");
    try {
      setMeldung((await ablauf()) ?? "");
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
    geaendert();
  }
  const verbinde = () => tue(async () => {
    const antwort = await frage<{ adresse: string }>("/anbindungen/google_kalender/verbinden", { methode: "POST", schluessel });
    window.location.href = antwort.adresse;          // weiter zur Anmeldung bei Google
  });

  if (!eingerichtet) return <span className="leise">Auf diesem Server noch nicht eingerichtet. Die Anleitung steht in docs/google.md.</span>;
  if (!verbindung) {
    return (
      <>
        <span className="leise">Dein Google Kalender ist noch nicht verbunden.</span>
        <button className="haupt klein" type="button" onClick={() => void verbinde()}>Mit Google verbinden</button>
        {meldung && <span className="fehler" role="alert">{meldung}</span>}
      </>
    );
  }
  return (
    <>
      <dl className="werte">
        <dt>Kalender</dt><dd>{verbindung.email || verbindung.name}</dd>
        <dt>Termine geholt</dt><dd>{verbindung.zuletzt_abgerufen_am ? vorKurzem(verbindung.zuletzt_abgerufen_am) : "noch nicht"}</dd>
      </dl>
      {verbindung.status === "fehler" && <span className="fehler" role="alert">{verbindung.fehler}</span>}
      <div className="knopfreihe zwei">
        <button type="button" className={sicher ? "gefahr" : ""} onClick={() => (sicher ? void tue(async () => {
          await frage("/anbindungen/google_kalender", { methode: "DELETE", schluessel });
          setSicher(false);
          return "Getrennt. Die gelesenen Termine sind gelöscht.";
        }) : setSicher(true))}>{sicher ? "Wirklich trennen?" : "Trennen"}</button>
        {verbindung.status === "fehler" && <button className="haupt klein" type="button" onClick={() => void verbinde()}>Neu verbinden</button>}
      </div>
      {meldung && <span className="leise" role="status">{meldung}</span>}
    </>
  );
}
