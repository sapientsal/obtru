import { useCallback, useEffect, useState } from "react";

import { frage } from "./server";
import { vorKurzem } from "./texte";

export type AgentLauf = {
  id: string; agent: string; aufgabe: string; status: "laeuft" | "fertig" | "fehler"; schritt: string; fortschritt: number | null;
  gesamt: number | null; ergebnis: string; fehler: string; begonnen_am: string; beendet_am: string | null;
};
export type Agent = { id: string; name: string; beschreibung: string; laeuft: AgentLauf[]; zuletzt: AgentLauf[] };
type PlanSchritt = { art: string; titel: string; status: "offen" | "laeuft" | "fertig" | "fehler"; ergebnis: string };
export type Plan = { id: string; auftrag: string; status: "laeuft" | "fertig" | "fehler"; schritte: PlanSchritt[]; erstellt_am: string };
export type AgentenStand = { agenten: Agent[]; plaene: Plan[]; arbeitet: boolean };

const ZEICHEN: Record<PlanSchritt["status"], string> = { offen: "○", laeuft: "●", fertig: "✓", fehler: "✗" };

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
  const [stand, setStand] = useState<AgentenStand | null>(null);
  const lade = useCallback(() => { frage<AgentenStand>("/agenten", { schluessel }).then(setStand, () => undefined); }, [schluessel]);
  useEffect(lade, [lade]);
  useEffect(() => {
    const uhr = window.setInterval(lade, stand?.arbeitet ? 2000 : 15000);
    return () => window.clearInterval(uhr);
  }, [stand?.arbeitet, lade]);

  return (
    <main className="seite mitleiste weit agentenseite">
      <div className="kopfzeile">
        <span className="etikett">{stand?.arbeitet ? "ES WIRD GEARBEITET" : "ALLES RUHIG"}</span>
      </div>
      <h1 className="links">Agenten</h1>
      <p className="leise breit">Hier siehst du, was Obtru im Hintergrund wirklich tut. Jeder Eintrag kommt aus dem Programm selbst, Schritt für
        Schritt, nicht aus einer Erzählung der KI.</p>
      {stand && stand.plaene.length > 0 && (
        <section className="spalte eng">
          <h2 className="etikett">PLÄNE AUS DEM GESPRÄCH</h2>
          {stand.plaene.map((plan) => (
            <div className={`karte spalte plan${plan.status === "laeuft" ? " aktiv" : ""}`} key={plan.id}>
              <span className="leise">„{plan.auftrag}“ · {vorKurzem(plan.erstellt_am)}</span>
              <ol className="planschritte">
                {plan.schritte.map((schritt, nr) => (
                  <li key={nr} className={schritt.status}>
                    <span className="zeichen" aria-label={schritt.status}>{ZEICHEN[schritt.status]}</span>
                    <span><strong>{schritt.titel}</strong>{schritt.ergebnis && <span>{schritt.ergebnis}</span>}</span>
                  </li>
                ))}
              </ol>
            </div>
          ))}
        </section>
      )}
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

/** Was die Lagezeile über die Agenten sagt: wer gerade woran arbeitet, sonst dass alle bereit sind. */
export function lageText(agenten: Agent[], plaene: Plan[] = []): string {
  const plan = plaene.find((p) => p.status === "laeuft");
  const schritt = plan?.schritte.findIndex((s) => s.status === "laeuft") ?? -1;
  if (plan && schritt >= 0) return `Plan: Schritt ${schritt + 1} von ${plan.schritte.length} · ${plan.schritte[schritt].titel}`;
  const laufend = agenten.flatMap((a) => a.laeuft.map((l) => ({ name: a.name, lauf: l })));
  if (!laufend.length) return "Agenten bereit";
  const erster = laufend[0];
  return `${erster.name}: ${erster.lauf.schritt || erster.lauf.aufgabe}${laufend.length > 1 ? ` · und ${laufend.length - 1} mehr` : ""}`;
}

/** Oben auf „Heute“ am Handy: was die Agenten gerade tun. Am Mac steht das in der Seitenleiste und rechts auf der Übersicht. */
export function AgentenZeile({ schluessel, zuAgenten }: { schluessel: string; zuAgenten: () => void }) {
  const [stand, setStand] = useState<AgentenStand | null>(null);
  const lade = useCallback(() => { frage<AgentenStand>("/agenten", { schluessel }).then(setStand, () => undefined); }, [schluessel]);
  useEffect(lade, [lade]);
  useEffect(() => {
    const uhr = window.setInterval(lade, stand?.arbeitet ? 3000 : 30000);
    return () => window.clearInterval(uhr);
  }, [stand?.arbeitet, lade]);
  if (!stand) return null;
  const lauf = stand.agenten.flatMap((a) => a.laeuft)[0];
  const wie = lauf ? prozent(lauf) : null;
  return (
    <button className="lage" type="button" onClick={zuAgenten}>
      <span className={`punkt ${stand.arbeitet ? "an" : ""}`} /><span className="lagetext">{lageText(stand.agenten, stand.plaene)}</span>
      {wie != null && <span className="balken" aria-hidden="true"><span style={{ width: `${wie}%` }} /></span>}
    </button>
  );
}
