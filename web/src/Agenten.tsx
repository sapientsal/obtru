import { useCallback, useEffect, useState } from "react";

import { frage } from "./server";
import { vorKurzem } from "./texte";

export type AgentLauf = {
  id: string; agent: string; aufgabe: string; status: "laeuft" | "fertig" | "fehler"; schritt: string; fortschritt: number | null;
  gesamt: number | null; ergebnis: string; fehler: string; begonnen_am: string; beendet_am: string | null;
};
type Agent = { id: string; name: string; beschreibung: string; laeuft: AgentLauf[]; zuletzt: AgentLauf[] };
type Stand = { agenten: Agent[]; arbeitet: boolean };

/** Wie lange ein Lauf gedauert hat oder schon läuft, etwa „12 s“ oder „4 min“. */
export function dauer(von: string, bis: string | null, jetzt: Date = new Date()): string {
  const sekunden = Math.max(0, Math.round(((bis ? new Date(bis) : jetzt).getTime() - new Date(von).getTime()) / 1000));
  return sekunden < 60 ? `${sekunden} s` : sekunden < 3600 ? `${Math.round(sekunden / 60)} min` : `${(sekunden / 3600).toFixed(1).replace(".", ",")} h`;
}

/** Wie weit ein Lauf ist, von 0 bis 100, oder null, wenn er es nicht sagt. */
export function prozent(lauf: Pick<AgentLauf, "fortschritt" | "gesamt">): number | null {
  if (lauf.fortschritt == null || !lauf.gesamt) return null;
  return Math.min(100, Math.round((lauf.fortschritt / lauf.gesamt) * 100));
}

/** Die Agenten: wer gerade was tut und was zuletzt geschah. Alles hier kommt aus den echten Arbeitsschritten. */
export function Agenten({ schluessel }: { schluessel: string }) {
  const [stand, setStand] = useState<Stand | null>(null);
  const lade = useCallback(() => { frage<Stand>("/agenten", { schluessel }).then(setStand, () => undefined); }, [schluessel]);
  useEffect(lade, [lade]);
  useEffect(() => {
    const uhr = window.setInterval(lade, stand?.arbeitet ? 2000 : 15000);
    return () => window.clearInterval(uhr);
  }, [stand?.arbeitet, lade]);

  return (
    <main className="seite mitleiste agentenseite">
      <div className="kopfzeile">
        <span className="etikett">{stand?.arbeitet ? "ES WIRD GEARBEITET" : "ALLES RUHIG"}</span>
      </div>
      <h1 className="links">Agenten</h1>
      <p className="leise breit">Hier siehst du, was Obtru im Hintergrund wirklich tut. Jeder Eintrag kommt aus dem Programm selbst, Schritt für
        Schritt, nicht aus einer Erzählung der KI.</p>
      {stand?.agenten.map((agent) => (
        <section className={`karte spalte agent${agent.laeuft.length ? " aktiv" : ""}`} key={agent.id}>
          <div className="agentkopf">
            <span className={`punkt ${agent.laeuft.length ? "an" : ""}`} />
            <div>
              <h2>{agent.name}</h2>
              <span className="leise">{agent.beschreibung}</span>
            </div>
            <span className="agentzustand">{agent.laeuft.length ? "arbeitet" : "bereit"}</span>
          </div>
          {agent.laeuft.map((lauf) => {
            const wie = prozent(lauf);
            return (
              <div className="agentjetzt" key={lauf.id}>
                <strong>{lauf.aufgabe}</strong>
                <span>{lauf.schritt || "Fängt an …"}</span>
                {wie != null && <div className="balken" role="progressbar" aria-valuenow={wie} aria-valuemin={0} aria-valuemax={100}>
                  <span style={{ width: `${wie}%` }} /></div>}
                <span className="leise">läuft seit {dauer(lauf.begonnen_am, null)}</span>
              </div>
            );
          })}
          {agent.zuletzt.length > 0 ? (
            <ul className="agentverlauf">
              {agent.zuletzt.map((lauf) => (
                <li key={lauf.id} className={lauf.status === "fehler" ? "fehlerhaft" : ""}>
                  <span className="wann">{vorKurzem(lauf.beendet_am ?? lauf.begonnen_am)}</span>
                  <span className="was"><strong>{lauf.aufgabe}</strong>
                    <span>{lauf.status === "fehler" ? `Fehler: ${lauf.fehler}` : lauf.ergebnis}</span></span>
                  <span className="wann">{dauer(lauf.begonnen_am, lauf.beendet_am)}</span>
                </li>
              ))}
            </ul>
          ) : !agent.laeuft.length && <span className="leise">Noch nichts getan.</span>}
        </section>
      ))}
    </main>
  );
}
