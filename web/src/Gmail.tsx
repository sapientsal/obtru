import { useState } from "react";

import type { Verbindung } from "./Postfach";
import { frage } from "./server";
import { vorKurzem } from "./texte";

type Eigenschaften = { schluessel: string; verbindung: Verbindung | undefined; geaendert: () => void };

/** Gmail mit App-Passwort: verbinden, Probe-Mail an sich selbst, trennen. */
export function Gmail({ schluessel, verbindung, geaendert }: Eigenschaften) {
  const [email, setEmail] = useState("");
  const [passwort, setPasswort] = useState("");
  const [meldung, setMeldung] = useState("");
  const [gut, setGut] = useState(false);
  const [beschaeftigt, setBeschaeftigt] = useState(false);
  const [sicher, setSicher] = useState(false);

  async function tue(ablauf: () => Promise<string>) {
    setMeldung("");
    setBeschaeftigt(true);
    try {
      setMeldung(await ablauf());
      setGut(true);
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
      setGut(false);
    }
    setBeschaeftigt(false);
    geaendert();
  }

  if (!verbindung) {
    return (
      <form className="portalanmeldung" onSubmit={(e) => {
        e.preventDefault();
        void tue(async () => {
          await frage("/anbindungen/gmail", { methode: "POST", daten: { email, passwort }, schluessel });
          setPasswort("");
          return "Verbunden. Tipp auf „Probe-Mail an mich“, um das Senden zu prüfen.";
        }).finally(() => setPasswort(""));
      }}>
        <label>Gmail-Adresse<input type="email" value={email} required autoComplete="off" onChange={(e) => setEmail(e.target.value)} /></label>
        <label>App-Passwort (16 Zeichen)<input type="password" value={passwort} required autoComplete="off"
          onChange={(e) => setPasswort(e.target.value)} /></label>
        <details className="leise">
          <summary>So bekommst du ein App-Passwort</summary>
          Im Google-Konto unter Sicherheit die Bestätigung in zwei Schritten einschalten. Dann oben im Google-Konto nach
          „App-Passwörter“ suchen, als Name „Obtru“ eintragen und auf Erstellen tippen. Das Passwort wird nur einmal angezeigt.
          Du kannst es dort jederzeit wieder löschen.
        </details>
        <span className="leise">Ich speichere das App-Passwort verschlüsselt und zeige es nie wieder an. Gesendet wird nur nach deinem Ja.</span>
        <button className="haupt klein" type="submit" disabled={beschaeftigt}>{beschaeftigt ? "Prüfe die Anmeldung …" : "Verbinden"}</button>
        {meldung && <span className={gut ? "leise" : "fehler"} role="alert">{meldung}</span>}
      </form>
    );
  }
  return (
    <>
      <dl className="werte">
        <dt>Gmail</dt><dd>{verbindung.email}</dd>
        <dt>Zuletzt genutzt</dt><dd>{verbindung.zuletzt_abgerufen_am ? vorKurzem(verbindung.zuletzt_abgerufen_am) : "noch nicht"}</dd>
      </dl>
      {verbindung.status === "fehler" && <span className="fehler" role="alert">{verbindung.fehler}</span>}
      <div className="knopfreihe zwei">
        <button type="button" className={sicher ? "gefahr" : ""} disabled={beschaeftigt}
          onClick={() => (sicher ? void tue(async () => {
            await frage("/anbindungen/gmail", { methode: "DELETE", schluessel });
            setSicher(false);
            return "Getrennt. Lösch das App-Passwort am besten auch in deinem Google-Konto.";
          }) : setSicher(true))}>{sicher ? "Wirklich trennen?" : "Trennen"}</button>
        <button type="button" disabled={beschaeftigt} onClick={() => void tue(async () => {
          const antwort = await frage<{ an: string }>("/anbindungen/gmail/probe", { methode: "POST", schluessel });
          return `Probe-Mail an ${antwort.an} gesendet. Schau in dein Postfach.`;
        })}>{beschaeftigt ? "Sende …" : "Probe-Mail an mich"}</button>
      </div>
      {meldung && <span className={gut ? "leise" : "fehler"} role="status">{meldung}</span>}
    </>
  );
}
