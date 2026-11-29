import { useCallback, useEffect, useState } from "react";

import { Hoertest } from "./Aussprache";
import { Freigaben } from "./Freigaben";
import { Kern } from "./Kern";
import { frage, type Ich, type Konto, type Protokolleintrag } from "./server";
import { fasseZusammen } from "./protokoll";
import { AKTIONEN, datum, ROLLEN, STATUS, uhrzeit } from "./texte";

type Eigenschaften = {
  schluessel: string; abgemeldet: (grund?: string) => void; zuSaetzen: () => void; zuAnbindungen: () => void; zuAngeboten: () => void;
  zumGedaechtnis: () => void;
};

/** Alles, was nicht jeden Tag gebraucht wird: Konto, Testwerkzeuge, Freigaben, Protokoll. */
export function Mehr({ schluessel, abgemeldet, zuSaetzen, zuAnbindungen, zuAngeboten, zumGedaechtnis }: Eigenschaften) {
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

  if (!ich) return <main className="seite mitleiste"><Kern groesse={96} /></main>;

  const ablauf = ich.firma.laeuft_ab_am ? ` · BIS ${datum(ich.firma.laeuft_ab_am)}` : "";

  return (
    <main className="seite mitleiste">
      <div className="kopfzeile">
        <span className="etikett">{(STATUS[ich.firma.status] ?? ich.firma.status).toUpperCase()}{ablauf}</span>
        <button className="schlicht" type="button" onClick={() => void abmelden()}>ABMELDEN</button>
      </div>
      <h1 className="links">Mehr</h1>
      <div className="karte">
        <div className="kartenkopf"><span>{ich.konto.name}</span><span className="leise">{ROLLEN[ich.konto.rolle] ?? ich.konto.rolle}</span></div>
        <span className="leise">{ich.firma.name} · {ich.konto.email}</span>
      </div>
      <button className="breit" type="button" onClick={zumGedaechtnis}>Gedächtnis</button>
      <button className="breit" type="button" onClick={zuAnbindungen}>Anbindungen</button>
      <button className="breit" type="button" onClick={zuAngeboten}>Angebotslisten</button>
      {ich.demo && (
        <section className="spalte eng">
          <h2 className="etikett">NUR IM DEMO-MODUS · ENTWICKLERWERKZEUGE</h2>
          <button className="breit" type="button" onClick={zuSaetzen}>Testsätze einsprechen und messen</button>
          <Hoertest schluessel={schluessel} />
          <Freigaben schluessel={schluessel} geaendert={ladeProtokoll} art="probe" />
        </section>
      )}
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
            {fasseZusammen(protokoll).slice(0, 8).map((eintrag) => (
              <div className="zeile" key={eintrag.id}>
                <span>{AKTIONEN[eintrag.aktion] ?? eintrag.aktion}{eintrag.anzahl > 1 ? ` · ${eintrag.anzahl}-mal` : ""}</span>
                <span className="leise">{uhrzeit(eintrag.zeit)}</span>
              </div>
            ))}
          </div>
        </section>
      )}
    </main>
  );
}
