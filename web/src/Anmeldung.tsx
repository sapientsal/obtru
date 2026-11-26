import { type FormEvent, useEffect, useState } from "react";

import { Kern } from "./Kern";
import { type Anmeldung as Ergebnis, type DemoKonto, frage, ServerFehler } from "./server";
import { ROLLEN, STATUS } from "./texte";

export function Anmeldung({ fertig }: { fertig: (ergebnis: Ergebnis) => void }) {
  const [email, setEmail] = useState("");
  const [passwort, setPasswort] = useState("");
  const [fehler, setFehler] = useState("");
  const [laeuft, setLaeuft] = useState(false);
  const [demo, setDemo] = useState<DemoKonto[]>([]);

  useEffect(() => {
    frage<DemoKonto[]>("/demo/konten").then(setDemo, () => setDemo([]));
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

  function absenden(ereignis: FormEvent) {
    ereignis.preventDefault();
    void melde("/anmelden", { email, passwort });
  }

  const firmen = [...new Set(demo.map((konto) => konto.firma))];

  return (
    <main className="seite">
      <Kern groesse={132} />
      <h1>Obtru</h1>
      <form className="spalte" onSubmit={absenden}>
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
      </form>

      {demo.length > 0 && (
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
        </section>
      )}
    </main>
  );
}
