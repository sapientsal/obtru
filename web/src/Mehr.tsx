import { Rueckmeldungen } from "./Rueckmeldungen";
import { ThemaSchalter } from "./Rahmen";
import { useCallback, useEffect, useState } from "react";

import { Hoertest } from "./Aussprache";
import { Freigaben } from "./Freigaben";
import { Figur } from "./Figur";
import { Mitteilungen } from "./Mitteilungen";
import { frage, type Ich, type Konto, type Protokolleintrag } from "./server";
import { fasseZusammen } from "./protokoll";
import { aktionText, datum, ROLLEN, STATUS, uhrzeit } from "./texte";

type Eigenschaften = {
  schluessel: string; abgemeldet: (grund?: string) => void; zuSaetzen: () => void; zuAnbindungen: () => void; zuAngeboten: () => void; zuLeads: () => void;
  zumGedaechtnis: () => void;
};

/** Alles, was nicht jeden Tag gebraucht wird: Konto, Testwerkzeuge, Freigaben, Protokoll. */
export function Mehr({ schluessel, abgemeldet, zuSaetzen, zuAnbindungen, zuAngeboten, zuLeads, zumGedaechtnis }: Eigenschaften) {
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

  if (!ich) return <main className="seite mitleiste"><Figur groesse={96} /></main>;

  const ablauf = ich.firma.laeuft_ab_am ? ` · BIS ${datum(ich.firma.laeuft_ab_am)}` : "";

  return (
    <main className="seite mitleiste">
      <div className="kopfzeile">
        <span className="etikett">{(STATUS[ich.firma.status] ?? ich.firma.status).toUpperCase()}{ablauf}</span>
        <button className="schlicht" type="button" onClick={() => void abmelden()}>ABMELDEN</button>
      </div>
      <h1 className="links">Einstellungen</h1>
      <Rueckmeldungen schluessel={schluessel} />
      <div className="karte aussehen"><div className="kartenkopf"><span>Aussehen</span><ThemaSchalter /></div></div>
      <div className="karte kontokarte">
        <span className="kugel" aria-hidden="true" />
        <div>
          <div className="kartenkopf"><span>{ich.konto.name}</span><span className="chip grau">{ROLLEN[ich.konto.rolle] ?? ich.konto.rolle}</span></div>
          <span className="leise">{ich.firma.name} · {ich.konto.email}</span>
        </div>
      </div>
      <Mitteilungen schluessel={schluessel} />
      <div className="karte liste wegweiser">
        {([["Gedächtnis", "Was Obtru über dich und die Firma weiß", zumGedaechtnis], ["Anbindungen", "Postfach, Gmail, Portale und Bereiche", zuAnbindungen],
          ["Händler-Angebote", "Listen, Händler und Mails", zuAngeboten],
          ["Leads", "Neue Kunden und Partner finden lassen", zuLeads]] as const).map(([name, was, gehe]) => (
          <button className="zeile" type="button" key={name} onClick={gehe}>
            <span><strong>{name}</strong><span className="leise">{was}</span></span><span className="leise" aria-hidden="true">›</span>
          </button>
        ))}
      </div>
      <section className="spalte">
        <h2 className="etikett">Diese Konten darfst du sehen</h2>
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
          <h2 className="etikett">Protokoll · zuletzt</h2>
          <div className="karte liste">
            {fasseZusammen(protokoll).slice(0, 8).map((eintrag) => (
              <div className="zeile" key={eintrag.id}>
                <span>{aktionText(eintrag.aktion, eintrag.modul, eintrag.ergebnis)}{eintrag.anzahl > 1 ? ` · ${eintrag.anzahl}-mal` : ""}</span>
                <span className="leise">{uhrzeit(eintrag.zeit)}</span>
              </div>
            ))}
          </div>
        </section>
      )}
      {ich.demo && (
        <details className="entwickler">
          <summary>Entwicklerwerkzeuge · nur im Demo-Modus</summary>
          <div className="spalte eng">
            <button className="breit" type="button" onClick={zuSaetzen}>Testsätze einsprechen und messen</button>
            <Hoertest schluessel={schluessel} />
            <Freigaben schluessel={schluessel} geaendert={ladeProtokoll} art="probe" />
          </div>
        </details>
      )}
    </main>
  );
}
