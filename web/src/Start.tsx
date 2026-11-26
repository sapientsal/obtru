import { useEffect, useState } from "react";

import { Kern } from "./Kern";
import { frage, type Ich, type Konto } from "./server";
import { datum, ROLLEN, STATUS } from "./texte";

type Eigenschaften = { schluessel: string; abgemeldet: (grund?: string) => void };

/** Vorläufige Startseite: zeigt, wer angemeldet ist und wen man sehen darf. */
export function Start({ schluessel, abgemeldet }: Eigenschaften) {
  const [ich, setIch] = useState<Ich | null>(null);
  const [kollegen, setKollegen] = useState<Konto[]>([]);

  useEffect(() => {
    Promise.all([
      frage<Ich>("/ich", { schluessel }),
      frage<Konto[]>("/kollegen", { schluessel }),
    ]).then(
      ([wer, liste]) => {
        setIch(wer);
        setKollegen(liste);
      },
      (grund: Error) => abgemeldet(grund.message),
    );
  }, [schluessel, abgemeldet]);

  async function abmelden() {
    await frage("/abmelden", { methode: "POST", schluessel }).catch(() => undefined);
    abgemeldet();
  }

  if (!ich) return <main className="seite"><Kern groesse={132} /></main>;

  const ablauf = ich.firma.laeuft_ab_am ? ` · BIS ${datum(ich.firma.laeuft_ab_am)}` : "";

  return (
    <main className="seite">
      <div className="kopfzeile">
        <span className="etikett">{(STATUS[ich.firma.status] ?? ich.firma.status).toUpperCase()}{ablauf}</span>
        <button className="schlicht" type="button" onClick={() => void abmelden()}>ABMELDEN</button>
      </div>
      <Kern groesse={132} />
      <h1>Hallo {ich.konto.name}</h1>
      <p className="hinweis">{(ROLLEN[ich.konto.rolle] ?? ich.konto.rolle).toUpperCase()} · {ich.firma.name.toUpperCase()}</p>
      <section className="spalte">
        <h2 className="etikett">DIESE KONTEN DARFST DU SEHEN</h2>
        <div className="karte liste">
          {kollegen.map((konto) => (
            <div className="zeile" key={konto.id}>
              <span>{konto.name}</span>
              <span className="leise">{ROLLEN[konto.rolle] ?? konto.rolle}</span>
            </div>
          ))}
        </div>
      </section>
    </main>
  );
}
