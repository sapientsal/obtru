import type { ReactNode } from "react";

export type Wechsel = { du: string; obtru: string };

/** Ein Wechsel im Gespräch: rechts, was die Person gesagt hat, links darunter, was Obtru geantwortet hat. */
function Zug({ du, kinder, jetzt = false }: { du: string; kinder?: ReactNode; jetzt?: boolean }) {
  return (
    <div className={`wechsel${jetzt ? " jetzt" : ""}`}>
      {du && <p className="du"><span className="wer">Du</span>{du}</p>}
      {kinder && <div className="obtru"><span className="wer">Obtru</span>{kinder}</div>}
    </div>
  );
}

/** Das Gespräch zum Nachlesen: frühere Wechsel klein und klar getrennt, der laufende groß. */
export function Wortwechsel({ verlauf, gehoert, woerter, hell }: { verlauf: Wechsel[]; gehoert: string; woerter: string[]; hell: number }) {
  return (
    <>
      {verlauf.map((w, i) => <Zug key={i} du={w.du} kinder={<p>{w.obtru}</p>} />)}
      {(gehoert || woerter.length > 0) && (
        <Zug jetzt du={gehoert} kinder={woerter.length > 0 && (
          <p className="gesagt">
            {woerter.map((wort, i) => <span key={i} className={i < hell ? "gesprochen" : ""}>{wort} </span>)}
          </p>
        )} />
      )}
    </>
  );
}
