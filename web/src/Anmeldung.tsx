import { type FormEvent, useEffect, useState } from "react";

import { PasswortFestlegen } from "./Einladen";
import { Figur } from "./Figur";
import { type Anmeldung as Ergebnis, type DemoKonto, frage, ServerFehler } from "./server";
import { ROLLEN, STATUS } from "./texte";

type Eigenschaften = { fertig: (ergebnis: Ergebnis) => void; alsAdmin: (schluessel: string) => void };

export type AdminZugang = { mit_passwort: boolean; ohne_passwort: boolean };

/** Wie man zur Admin-Seite kommt: mit Passwort, über den Knopf der Test-Umgebung oder gar nicht. */
export function adminWeg(zugang: AdminZugang | null): "passwort" | "knopf" | "keiner" {
  return zugang?.mit_passwort ? "passwort" : zugang?.ohne_passwort ? "knopf" : "keiner";
}

export function Anmeldung({ fertig, alsAdmin }: Eigenschaften) {
  const [email, setEmail] = useState("");
  const [passwort, setPasswort] = useState("");
  const [fehler, setFehler] = useState("");
  const [laeuft, setLaeuft] = useState(false);
  const [demo, setDemo] = useState<DemoKonto[]>([]);
  const [adminZugang, setAdminZugang] = useState<AdminZugang | null>(null);
  const [adminOffen, setAdminOffen] = useState(false);
  const [adminPasswort, setAdminPasswort] = useState("");
  const [adminFehler, setAdminFehler] = useState("");      // eigene Meldung, damit sie nicht auch beim normalen Login erscheint
  const einladung = new URLSearchParams(window.location.search).get("einladung");

  useEffect(() => {
    frage<DemoKonto[]>("/demo/konten").then(setDemo, () => setDemo([]));
    frage<AdminZugang>("/admin/zugang").then(setAdminZugang, () => setAdminZugang(null));
  }, []);

  async function melde(pfad: string, daten: unknown) {
    setFehler("");
    setLaeuft(true);
    try {
      fertig(await frage<Ergebnis>(pfad, { methode: "POST", daten }));
    } catch (grund) {
      setFehler(grund instanceof ServerFehler ? grund.message : "Das hat nicht geklappt");
    } finally {
      setLaeuft(false);
    }
  }

  async function oeffneAdmin(passwort?: string) {
    setFehler("");
    setAdminFehler("");
    try {
      const antwort = passwort === undefined
        ? await frage<{ schluessel: string }>("/demo/admin-anmelden", { methode: "POST" })
        : await frage<{ schluessel: string }>("/admin/anmelden", { methode: "POST", daten: { passwort } });
      setAdminPasswort("");
      alsAdmin(antwort.schluessel);
    } catch (grund) {
      const meldung = grund instanceof ServerFehler ? grund.message : "Das hat nicht geklappt";
      if (passwort === undefined) setFehler(meldung);
      else setAdminFehler(meldung);
    }
  }

  function absenden(ereignis: FormEvent) {
    ereignis.preventDefault();
    void melde("/anmelden", { email, passwort });
  }

  const firmen = [...new Set(demo.map((konto) => konto.firma))];

  return (
    <main className="seite">
      <Figur groesse={132} />
      <h1>Obtru</h1>
      {einladung ? <PasswortFestlegen einladung={einladung} fertig={fertig} /> : <form className="spalte" onSubmit={absenden}>
        <label>
          E-Mail
          <input type="email" autoComplete="username" required value={email}
            onChange={(e) => setEmail(e.target.value)} />
        </label>
        <label>
          Passwort
          <input type="password" autoComplete="current-password" required value={passwort}
            onChange={(e) => setPasswort(e.target.value)} />
        </label>
        {fehler && <p className="fehler" role="alert">{fehler}</p>}
        <button className="haupt" type="submit" disabled={laeuft}>Anmelden</button>
      </form>}

      {demo.length > 0 && !einladung && (
        <section className="spalte">
          <h2 className="etikett">TESTKONTEN · DIREKT ANMELDEN</h2>
          {firmen.map((firma) => {
            const konten = demo.filter((konto) => konto.firma === firma);
            return (
              <div className="karte" key={firma}>
                <div className="kartenkopf">
                  <span>{firma}</span>
                  <span className="etikett">{(STATUS[konten[0].status] ?? konten[0].status).toUpperCase()}</span>
                </div>
                <div className="knopfreihe">
                  {konten.map((konto) => (
                    <button key={konto.email} type="button" disabled={laeuft}
                      onClick={() => void melde("/demo/anmelden", { email: konto.email })}>
                      {ROLLEN[konto.rolle] ?? konto.rolle}
                    </button>
                  ))}
                </div>
              </div>
            );
          })}
          {adminWeg(adminZugang) === "knopf" && (
            <div className="karte">
              <div className="kartenkopf">
                <span>Obtru Admin</span>
                <span className="etikett">ALLE FIRMEN</span>
              </div>
              <button type="button" onClick={() => void oeffneAdmin()}>Admin-Seite öffnen</button>
            </div>
          )}
        </section>
      )}

      {adminWeg(adminZugang) === "passwort" && !einladung && (
        <section className="spalte">
          {adminOffen ? (
            <form className="karte" onSubmit={(e) => { e.preventDefault(); void oeffneAdmin(adminPasswort); }}>
              <div className="kartenkopf">
                <span>Obtru Admin</span>
                <span className="etikett">ALLE FIRMEN</span>
              </div>
              <label>
                Admin-Passwort
                <input type="password" autoComplete="off" required autoFocus value={adminPasswort}
                  onChange={(e) => setAdminPasswort(e.target.value)} />
              </label>
              {adminFehler && <p className="fehler" role="alert">{adminFehler}</p>}
              <button type="submit">Admin-Seite öffnen</button>
            </form>
          ) : <button className="schlicht" type="button" onClick={() => { setAdminFehler(""); setAdminOffen(true); }}>ADMIN</button>}
        </section>
      )}
    </main>
  );
}
