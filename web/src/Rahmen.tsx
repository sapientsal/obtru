import { useCallback, useEffect, useState, type ReactNode } from "react";

import type { AgentLauf } from "./Agenten";
import { prozent } from "./Agenten";
import { Figur } from "./Figur";
import { StoppKnopf } from "./Stopp";
import { frage } from "./server";
import { anderes, liesThema, setzeThema } from "./thema";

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

/** Der Schalter für hell und dunkel. Steht in der Seitenleiste und unter „Mehr“. */
export function ThemaSchalter() {
  const [thema, setThema] = useState(liesThema);
  const wechsle = () => { const neu = anderes(thema); setzeThema(neu); setThema(neu); };
  return (
    <button type="button" className="nav themaschalter" onClick={wechsle} aria-label={thema === "hell" ? "Auf dunkel umschalten" : "Auf hell umschalten"}>
      <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
        {thema === "hell" ? <path d="M20 14.5A8 8 0 0 1 9.5 4 8 8 0 1 0 20 14.5z" />
          : <><circle cx="12" cy="12" r="4" /><path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5L19 19M5 19l1.5-1.5M17.5 6.5L19 5" /></>}
      </svg>
      <span>{thema === "hell" ? "Dunkel" : "Hell"}</span>
    </button>
  );
}

/** Wo man in der Seitenleiste hingehen kann. */
export type Ort = "heute" | "aufgaben" | "agenten" | "gedaechtnis" | "mehr" | "angebote" | "leads" | "anbindungen" | "post" | "meetings" | "anrufe";

type Laufend = { agent: string; lauf: AgentLauf };
type Stand = { agenten: { name: string; laeuft: AgentLauf[] }[]; arbeitet: boolean };

/** Alle Läufe, die gerade arbeiten, mit dem Namen ihres Agenten. */
export function laufende(stand: Stand | null): Laufend[] {
  return (stand?.agenten ?? []).flatMap((a) => a.laeuft.map((lauf) => ({ agent: a.name, lauf })));
}

type Eigenschaften = {
  schluessel: string; ort: Ort | null; gehe: (ort: Ort) => void; sprechen: () => void; wartet: number; spricht: boolean; mails?: number;
};

/** Die Seitenleiste am Mac: oben das Tägliche, dann die Bereiche der Firma, dann was die Agenten gerade tun. */
export function Seitenleiste({ schluessel, ort, gehe, sprechen, wartet, spricht, mails: mailsWarten = 0 }: Eigenschaften) {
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
      <div className="marke-obtru"><Figur groesse={34} still /><b>Obtru</b></div>
      {ort !== "heute" && (
        <button type="button" className={`fragen ${spricht ? "an" : ""}`} onClick={sprechen} aria-pressed={spricht}>
          <Figur groesse={26} zustand={spricht ? "hoert" : "ruht"} still={!spricht} />{spricht ? "Gespräch schließen" : "Obtru fragen"}
        </button>
      )}

      <div className="navgruppe">
        {punkt("heute", "Heute", wartet > 0 && <span className="zahl gold" aria-label={`${wartet} warten auf dich`}>{wartet}</span>)}
        {punkt("aufgaben", "Aufgaben")}
        {punkt("post", "Post", mailsWarten > 0 && <span className="zahl">{mailsWarten}</span>)}
        {punkt("meetings", "Meetings")}
        {punkt("anrufe", "Anrufe")}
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

      {jetzt.length > 0 && <div className="navgruppe">
        <div className="navtitel">Agenten jetzt</div>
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
        <StoppKnopf schluessel={schluessel} text={jetzt.length > 1 ? "Alle stoppen" : "Stoppen"} fertig={lade} />
      </div>}

      <div className="navgruppe unten">
        {punkt("gedaechtnis", "Gedächtnis")}
        {punkt("anbindungen", "Anbindungen")}
        {punkt("mehr", "Einstellungen")}
        <ThemaSchalter />
      </div>
    </nav>
  );
}
