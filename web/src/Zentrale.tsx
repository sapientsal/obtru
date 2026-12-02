/** Die Zentrale oben auf der Übersicht am Mac (Entscheidung 045): links sprechen, rechts vier Zahlen auf einen Blick. */

import { Figur } from "./Figur";

export type Zahl = { id: "ja" | "mails" | "termine" | "aufgaben"; name: string; wert: number; klein: string; wichtig: boolean };
type Lage = { ja: number; mails: number; termine: number; faellig: number };

/** Die vier Kacheln. „Braucht dein Ja“ leuchtet, sobald etwas wartet; der Rest bleibt ruhig. */
export function zahlen({ ja, mails, termine, faellig }: Lage): Zahl[] {
  return [
    { id: "ja", name: "Braucht dein Ja", wert: ja, klein: ja > 0 ? "wartet auf dich" : "nichts offen", wichtig: ja > 0 },
    { id: "mails", name: "Mails warten", wert: mails, klein: "auf deine Antwort", wichtig: false },
    { id: "termine", name: "Termine heute", wert: termine, klein: termine > 0 ? "im Kalender" : "freier Tag", wichtig: false },
    { id: "aufgaben", name: "Heute fällig", wert: faellig, klein: faellig === 1 ? "Aufgabe" : "Aufgaben", wichtig: false },
  ];
}

const BILD: Record<Zahl["id"], JSX.Element> = {
  ja: <path d="M5 12l5 5 9-10" />,
  mails: <><path d="M3 7h18v12H3z" /><path d="M3 7l9 6 9-6" /></>,
  termine: <><rect x="4" y="5" width="16" height="15" rx="2" /><path d="M4 10h16M9 3v4M15 3v4" /></>,
  aufgaben: <><path d="M9 6h11M9 12h11M9 18h11" /><path d="M4 6h.01M4 12h.01M4 18h.01" /></>,
};

type Eigenschaften = { lage: Lage; fragen: string[]; sprechen: (frage?: string) => void; oeffne: (id: Zahl["id"]) => void };

export function Zentrale({ lage, fragen, sprechen, oeffne }: Eigenschaften) {
  return (
    <section className="zentrale" aria-label="Auf einen Blick">
      <div className="karte sprechkachel">
        <button type="button" className="orb" aria-label="Mit Obtru sprechen" onClick={() => sprechen()}><Figur groesse={84} /></button>
        <div className="sprechtext">
          <strong>Womit soll ich anfangen?</strong>
          <span className="leise">Sprich mit mir oder tipp eine Frage an.</span>
          <div className="schnellfragen">
            {fragen.map((text) => <button key={text} type="button" onClick={() => sprechen(text)}>{text}</button>)}
          </div>
        </div>
        <button type="button" className="haupt" onClick={() => sprechen()}>Sprechen</button>
      </div>
      <div className="zahlkacheln">
        {zahlen(lage).map((z) => (
          <button type="button" key={z.id} className={`karte zahlkachel${z.wichtig ? " wichtig" : ""}`} onClick={() => oeffne(z.id)}>
            <span className="bild" aria-hidden="true">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">{BILD[z.id]}</svg>
            </span>
            <span className="wert">{z.wert}</span>
            <span className="name">{z.name}</span>
            <span className="klein">{z.klein}</span>
          </button>
        ))}
      </div>
    </section>
  );
}
