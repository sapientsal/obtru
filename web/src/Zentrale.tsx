import { useEffect, useState } from "react";

import { type Briefing, VORLESEN } from "./Briefing";
import { Figur } from "./Figur";
import { frage, type Ich } from "./server";
import { tagesgruss } from "./texte";

/** Die Begrüßung am Arbeitsplatz (Entscheidung 045): Obtru sagt in einem Satz, was los ist, darunter der Tag in vier Zahlen. */

export type Zahl = { id: "ja" | "mails" | "termine" | "aufgaben"; name: string; wert: number; klein: string; wichtig: boolean };
export type Tageslage = { ja: number; mails: number; termine: number; faellig: number };

/** Die vier Zahlen. „Braucht dein Ja“ leuchtet, sobald etwas wartet; der Rest bleibt ruhig. */
export function zahlen({ ja, mails, termine, faellig }: Tageslage): Zahl[] {
  return [
    { id: "ja", name: "Braucht dein Ja", wert: ja, klein: ja > 0 ? "wartet auf dich" : "nichts offen", wichtig: ja > 0 },
    { id: "mails", name: "Mails warten", wert: mails, klein: "auf deine Antwort", wichtig: false },
    { id: "termine", name: "Termine heute", wert: termine, klein: termine > 0 ? "im Kalender" : "freier Tag", wichtig: false },
    { id: "aufgaben", name: "Heute fällig", wert: faellig, klein: faellig === 1 ? "Aufgabe" : "Aufgaben", wichtig: false },
  ];
}

/** Zählt von null bis zum Wert hoch, damit die Zahl lebt. Wer Bewegung abgestellt hat, sieht sie sofort. */
export function Zaehler({ wert }: { wert: number }) {
  const [zeigt, setZeigt] = useState(0);
  useEffect(() => {
    if (window.matchMedia?.("(prefers-reduced-motion: reduce)").matches || wert <= 0) return setZeigt(wert);
    let schritt = 0;
    const uhr = window.setInterval(() => {
      schritt += 1;
      setZeigt(Math.round((wert * Math.min(schritt, 12)) / 12));
      if (schritt >= 12) window.clearInterval(uhr);
    }, 40);
    return () => window.clearInterval(uhr);
  }, [wert]);
  return <>{zeigt}</>;
}

const FRAGEN = ["Was steht bei mir an?", "Was fällt dir auf?"];
type Eigenschaften = { schluessel: string; lage: Tageslage; ersatz: string; sprechen: (frage?: string) => void; gehe: (ziel: string) => void; handy?: boolean };
const ZIEL: Record<Zahl["id"], string> = { ja: "heute", mails: "post", termine: "post", aufgaben: "aufgaben" };

export function Begruessung({ schluessel, lage, ersatz, sprechen, gehe, handy = false }: Eigenschaften) {
  const [ich, setIch] = useState<Ich | null>(null);
  const [briefing, setBriefing] = useState<Briefing | null>(null);
  useEffect(() => {
    frage<Ich>("/ich", { schluessel }).then(setIch, () => undefined);
    frage<Briefing>("/briefing", { schluessel }).then(setBriefing, () => undefined);
  }, [schluessel]);
  return (
    <div className="begruessung">
      {handy && <button type="button" className="kernknopf" aria-label="Mit Obtru sprechen" onClick={() => sprechen()}><Figur groesse={128} /></button>}
      <h1>{tagesgruss(new Date().getHours())}{ich ? `, ${ich.konto.name.split(" ")[0]}` : ""}</h1>
      <p className="sprechblase">{ersatz}</p>
      <div className="schnellfragen">
        {briefing && <button type="button" className="vor" onClick={() => sprechen(VORLESEN)}>▶ Briefing vorlesen</button>}
        {FRAGEN.map((text) => <button key={text} type="button" onClick={() => sprechen(text)}>{text}</button>)}
      </div>
      <div className="tageszahlen">
        {zahlen(lage).filter((z) => z.id !== "ja").map((z) => (
          <button type="button" key={z.id} onClick={() => gehe(ZIEL[z.id])}>
            <b><Zaehler wert={z.wert} /></b><span>{z.name}</span>
          </button>
        ))}
        {handy && <button type="button" onClick={() => gehe("meetings")}><span>Meetings</span></button>}
        {handy && <button type="button" onClick={() => gehe("anrufe")}><span>Anrufe</span></button>}
      </div>
    </div>
  );
}
