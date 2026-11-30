import { useCallback, useEffect, useState, type ReactNode } from "react";

import type { AgentLauf } from "./Agenten";
import { prozent } from "./Agenten";
import { StoppKnopf } from "./Stopp";
import { frage } from "./server";

/** Ab dieser Breite bekommt Obtru die Seitenleiste wie eine Mac-App; darunter bleibt die Leiste unten wie auf dem Handy. */
export const BREIT_AB = 1024;

/** Ob der Bildschirm breit genug für die Seitenleiste ist. Folgt dem Fenster, wenn es größer oder kleiner gezogen wird. */
export function useBreit(): boolean {
  const abfrage = `(min-width: ${BREIT_AB}px)`;
  const [breit, setBreit] = useState(() => typeof window !== "undefined" && window.matchMedia?.(abfrage).matches === true);
  useEffect(() => {
    const liste = window.matchMedia?.(abfrage);
    if (!liste) return;
    const neu = () => setBreit(liste.matches);
    liste.addEventListener("change", neu);
    return () => liste.removeEventListener("change", neu);
  }, [abfrage]);
  return breit;
}

/** Wo man in der Seitenleiste hingehen kann. */
export type Ort = "heute" | "aufgaben" | "agenten" | "gedaechtnis" | "mehr" | "angebote" | "leads" | "anbindungen";

type Laufend = { agent: string; lauf: AgentLauf };
type Stand = { agenten: { name: string; laeuft: AgentLauf[] }[]; arbeitet: boolean };

/** Alle Läufe, die gerade arbeiten, mit dem Namen ihres Agenten. */
export function laufende(stand: Stand | null): Laufend[] {
  return (stand?.agenten ?? []).flatMap((a) => a.laeuft.map((lauf) => ({ agent: a.name, lauf })));
}

type Eigenschaften = {
  schluessel: string; ort: Ort | null; gehe: (ort: Ort) => void; sprechen: () => void; wartet: number; spricht: boolean;
};

/** Die Seitenleiste am Mac: oben das Tägliche, dann die Bereiche der Firma, dann was die Agenten gerade tun. */
export function Seitenleiste({ schluessel, ort, gehe, sprechen, wartet, spricht }: Eigenschaften) {
  const [stand, setStand] = useState<Stand | null>(null);
  const [mails, setMails] = useState({ entwuerfe: 0, antworten: 0 });
  const lade = useCallback(() => {
    frage<Stand>("/agenten", { schluessel }).then(setStand, () => undefined);
    frage<{ entwuerfe: number; antworten: number }>("/angebote/mails/zahl", { schluessel }).then(setMails, () => undefined);
  }, [schluessel]);
  useEffect(lade, [lade]);
  useEffect(() => {
    const uhr = window.setInterval(lade, stand?.arbeitet ? 3000 : 20000);
    return () => window.clearInterval(uhr);
  }, [stand?.arbeitet, lade]);

  const jetzt = laufende(stand);
  const punkt = (ziel: Ort, name: string, zahl?: ReactNode) => (
    <button type="button" className="nav" aria-current={ort === ziel ? "page" : undefined} onClick={() => gehe(ziel)}>
      <span>{name}</span>{zahl}
    </button>
  );

  return (
    <nav className="seitenleiste" aria-label="Hauptbereiche">
      <div className="marke-obtru"><span className="kugel" aria-hidden="true" /><b>Obtru</b></div>
      <button type="button" className={`fragen ${spricht ? "an" : ""}`} onClick={sprechen} aria-pressed={spricht}>
        <span className="kugel klein" aria-hidden="true" />{spricht ? "Gespräch läuft" : "Obtru fragen"}
      </button>

      <div className="navgruppe">
        {punkt("heute", "Übersicht", wartet > 0 && <span className="zahl gold" aria-label={`${wartet} warten auf dich`}>{wartet}</span>)}
        {punkt("aufgaben", "Aufgaben")}
        {punkt("agenten", "Agenten", jetzt.length > 0 && <span className="zahl">{jetzt.length} aktiv</span>)}
      </div>

      <div className="navgruppe">
        <div className="navtitel">Bereiche</div>
        {punkt("angebote", "Händler-Angebote", mails.entwuerfe > 0
          ? <span className="zahl gold" aria-label={`${mails.entwuerfe} Mails bereit`}>{mails.entwuerfe}</span>
          : mails.antworten > 0 && <span className="zahl gruen">{mails.antworten} neu</span>)}
        {punkt("leads", "Leads")}
        <button type="button" className="nav leise" onClick={() => gehe("anbindungen")}><span>+ Bereich hinzufügen</span></button>
      </div>

      <div className="navgruppe">
        <div className="navtitel">Agenten jetzt</div>
        {jetzt.length === 0 && <span className="ruhig"><span className="punkt" />Alle bereit</span>}
        {jetzt.slice(0, 3).map(({ agent, lauf }) => {
          const wie = prozent(lauf);
          return (
            <button type="button" className="agentjetzt-klein" key={lauf.id} onClick={() => gehe("agenten")}>
              <span className="oben"><span className="punkt an" /><b>{agent}</b>{wie != null && <span className="zahl">{wie} %</span>}</span>
              <span className="was">{lauf.schritt || lauf.aufgabe}</span>
              {wie != null && <span className="balken"><span style={{ width: `${wie}%` }} /></span>}
            </button>
          );
        })}
        {jetzt.length > 0 && <StoppKnopf schluessel={schluessel} text={jetzt.length > 1 ? "Alle stoppen" : "Stoppen"} fertig={lade} />}
      </div>

      <div className="navgruppe unten">
        {punkt("gedaechtnis", "Gedächtnis")}
        {punkt("anbindungen", "Anbindungen")}
        {punkt("mehr", "Einstellungen")}
      </div>
    </nav>
  );
}
