import { useCallback, useEffect, useState } from "react";

import { Freigaben } from "./Freigaben";
import { Kern } from "./Kern";
import { frage, type Ich, type Konto, type Protokolleintrag } from "./server";
import { AKTIONEN, datum, ROLLEN, STATUS, uhrzeit } from "./texte";

type Eigenschaften = { schluessel: string; abgemeldet: (grund?: string) => void; zurSprache: () => void; zuSaetzen: () => void; zumGedaechtnis: () => void };

/** Vorläufige Startseite: wer angemeldet ist, Freigaben, sichtbare Konten, Protokoll. */
export function Start({ schluessel, abgemeldet, zurSprache, zuSaetzen, zumGedaechtnis }: Eigenschaften) {
  const [ich, setIch] = useState<Ich | null>(null);
  const [kollegen, setKollegen] = useState<Konto[]>([]);
  const [protokoll, setProtokoll] = useState<Protokolleintrag[]>([]);

  const ladeProtokoll = useCallback(() => {
    frage<Protokolleintrag[]>("/protokoll", { schluessel }).then(setProtokoll, () => undefined);
  }, [schluessel]);

  useEffect(() => {
    Promise.all([
      frage<Ich>("/ich", { schluessel }),
      frage<Konto[]>("/kollegen", { schluessel }),
    ]).then(
      ([wer, liste]) => {
        setIch(wer);
        setKollegen(liste);
        ladeProtokoll();
      },
      (grund: Error) => abgemeldet(grund.message),
    );
  }, [schluessel, abgemeldet, ladeProtokoll]);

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
      <button className="haupt breit" type="button" onClick={zurSprache}>Mit Obtru sprechen</button>
      <button className="breit" type="button" onClick={zumGedaechtnis}>Gedächtnis</button>
      <button className="breit" type="button" onClick={zuSaetzen}>Testsätze einsprechen und messen</button>
      <Freigaben schluessel={schluessel} geaendert={ladeProtokoll} />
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
      {protokoll.length > 0 && (
        <section className="spalte">
          <h2 className="etikett">PROTOKOLL · ZULETZT</h2>
          <div className="karte liste">
            {protokoll.slice(0, 8).map((eintrag) => (
              <div className="zeile" key={eintrag.id}>
                <span>{AKTIONEN[eintrag.aktion] ?? eintrag.aktion}</span>
                <span className="leise">{uhrzeit(eintrag.zeit)}</span>
              </div>
            ))}
          </div>
        </section>
      )}
    </main>
  );
}
