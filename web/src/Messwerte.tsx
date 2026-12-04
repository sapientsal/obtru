import { betrag } from "./texte";

export type Schritte = { ende_erkennen: number | null; denken: number | null; stimme: number | null; antwortzeit: number | null };
export type Antwort = {
  frage: string; antwort: string; abgebrochen: boolean; fehler: string; vorbereitet: boolean;
  schritte: Schritte; kopf: string; kosten?: { summe: number; verworfen: number; ohne_preis: string[] };
};

export const sek = (wert: number | null) => (wert === null ? "–" : `${wert.toFixed(2).replace(".", ",")} s`);
export const schnell = (antwort: Antwort) => (antwort.schritte.antwortzeit ?? 9) < 1;

/** Die Zeiten und Kosten der letzten Antworten, neueste zuerst. */
export function Messwerte({ antworten }: { antworten: Antwort[] }) {
  if (antworten.length === 0) return <p className="leise">Noch keine Antworten in diesem Gespräch.</p>;
  return (
    <section className="spalte eng">
      {antworten.map((a, nummer) => (
        <div className="karte" key={antworten.length - nummer}>
          <div className="kartenkopf">
            <span>{a.frage}</span>
            <span className={`marke ${schnell(a) ? "gut" : "schlecht"}`}>{sek(a.schritte.antwortzeit)}</span>
          </div>
          <dl className="werte">
            <dt>Ende erkannt</dt><dd>{sek(a.schritte.ende_erkennen)}</dd>
            <dt>Denken{a.vorbereitet ? " (vorbereitet)" : ""}</dt><dd>{sek(a.schritte.denken)}</dd>
            <dt>Stimme</dt><dd>{sek(a.schritte.stimme)}</dd>
            {a.kosten && <><dt>Kosten dieser Antwort</dt><dd>{betrag(a.kosten.summe)}</dd></>}
          </dl>
          {a.abgebrochen && <span className="leise">{a.fehler || "Unterbrochen"}</span>}
        </div>
      ))}
    </section>
  );
}
