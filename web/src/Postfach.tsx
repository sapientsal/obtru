import { useState } from "react";

import { frage } from "./server";
import { vorKurzem } from "./texte";

export type Verbindung = { name: string; email: string; status: string; fehler: string; zuletzt_abgerufen_am: string | null; postfach?: boolean };
type Eigenschaften = { schluessel: string; verbindung: Verbindung | undefined; eingerichtet: boolean; geaendert: () => void };

/** Das eigene Outlook-Postfach: verbinden, Stand ansehen, jetzt abrufen, trennen. */
export function Postfach({ schluessel, verbindung, eingerichtet, geaendert }: Eigenschaften) {
  const [meldung, setMeldung] = useState("");
  const [beschaeftigt, setBeschaeftigt] = useState(false);
  const [sicher, setSicher] = useState(false);

  async function tue(ablauf: () => Promise<string | void>) {
    setMeldung("");
    setBeschaeftigt(true);
    try {
      setMeldung((await ablauf()) ?? "");
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
    setBeschaeftigt(false);
    geaendert();
  }

  const verbinde = () => tue(async () => {
    const antwort = await frage<{ adresse: string }>("/anbindungen/outlook/verbinden", { methode: "POST", schluessel });
    window.location.href = antwort.adresse;          // weiter zur Anmeldung bei Microsoft
  });
  const rufeAb = () => tue(async () => {
    const antwort = await frage<{ mails: number; termine: number }>("/post/abrufen", { methode: "POST", schluessel });
    return antwort.mails === 0 ? "Keine neuen Mails." : `${antwort.mails === 1 ? "1 neue Mail" : `${antwort.mails} neue Mails`} eingeordnet.`;
  });
  const trenne = () => tue(async () => {
    await frage("/anbindungen/outlook", { methode: "DELETE", schluessel });
    setSicher(false);
    return "Getrennt. Alles, was ich gelesen hatte, ist gelöscht.";
  });

  if (!eingerichtet) {
    return <span className="leise">Auf diesem Server noch nicht eingerichtet. Die Anleitung steht in docs/outlook.md.</span>;
  }
  if (!verbindung) {
    return (
      <>
        <span className="leise">Dein Postfach ist noch nicht verbunden.</span>
        <button className="haupt klein" type="button" disabled={beschaeftigt} onClick={() => void verbinde()}>Mit Outlook verbinden</button>
        {meldung && <span className="fehler" role="alert">{meldung}</span>}
      </>
    );
  }
  return (
    <>
      <dl className="werte">
        <dt>Postfach</dt><dd>{verbindung.email || verbindung.name}</dd>
        <dt>Zuletzt abgerufen</dt><dd>{verbindung.zuletzt_abgerufen_am ? vorKurzem(verbindung.zuletzt_abgerufen_am) : "noch nicht"}</dd>
      </dl>
      {verbindung.status === "fehler" && <span className="fehler" role="alert">{verbindung.fehler}</span>}
      <div className="knopfreihe zwei">
        <button type="button" className={sicher ? "gefahr" : ""} disabled={beschaeftigt}
          onClick={() => (sicher ? void trenne() : setSicher(true))}>{sicher ? "Wirklich trennen?" : "Trennen"}</button>
        {verbindung.status === "fehler"
          ? <button className="haupt klein" type="button" disabled={beschaeftigt} onClick={() => void verbinde()}>Neu verbinden</button>
          : <button type="button" disabled={beschaeftigt} onClick={() => void rufeAb()}>{beschaeftigt ? "Rufe ab …" : "Jetzt abrufen"}</button>}
      </div>
      {meldung && <span className="leise" role="status">{meldung}</span>}
    </>
  );
}
