import { useCallback, useEffect, useState } from "react";

import { StoppKnopf } from "./Stopp";
import { frage } from "./server";
import { vorKurzem } from "./texte";

export type AgentLauf = {
  id: string; agent: string; aufgabe: string; status: "laeuft" | "fertig" | "fehler" | "gestoppt"; schritt: string; fortschritt: number | null;
  gesamt: number | null; ergebnis: string; fehler: string; begonnen_am: string; beendet_am: string | null;
};
export type Agent = { id: string; name: string; beschreibung: string; laeuft: AgentLauf[]; zuletzt: AgentLauf[]; heute?: { fertig: number; fehler: number } };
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

/** Für die Kacheln: wie viele Läufe heute fertig wurden, wie viele scheiterten und welcher Fehler zuletzt kam. */
export function tageszahlen(agenten: Agent[]): { erledigt: number; fehler: number; letzter: { agent: string; wann: string } | null } {
  const fehler = agenten.flatMap((a) => a.zuletzt.filter((l) => l.status === "fehler").map((l) => ({ agent: a.name, wann: l.beendet_am ?? l.begonnen_am })))
    .sort((x, y) => y.wann.localeCompare(x.wann));
  return {
    erledigt: agenten.reduce((summe, a) => summe + (a.heute?.fertig ?? 0), 0),
    fehler: agenten.reduce((summe, a) => summe + (a.heute?.fehler ?? 0), 0),
    letzter: fehler[0] ?? null,
  };
}

export const SYMBOL: Record<string, JSX.Element> = {
  post: <><path d="M3 7h18v12H3z" /><path d="M3 7l9 6 9-6" /></>,
  browser: <><circle cx="12" cy="12" r="9" /><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18" /></>,
  schreib: <path d="M4 20h4L19 9l-4-4L4 16z" />,
  recherche: <><circle cx="11" cy="11" r="6" /><path d="M20 20l-4.5-4.5" /></>,
};

/** Die Agenten: wer gerade was tut und was zuletzt geschah. Alles hier kommt aus den echten Arbeitsschritten. */
export function Agenten({ schluessel }: { schluessel: string }) {
  const [stand, setStand] = useState<AgentenStand | null>(null);
  const [mails, setMails] = useState(0);
  const lade = useCallback(() => {
    frage<AgentenStand>("/agenten", { schluessel }).then(setStand, () => undefined);
    frage<{ entwuerfe: number }>("/angebote/mails/zahl", { schluessel }).then((z) => setMails(z.entwuerfe), () => undefined);
  }, [schluessel]);
  useEffect(lade, [lade]);
  useEffect(() => {
    const uhr = window.setInterval(lade, stand?.arbeitet ? 2000 : 15000);
    return () => window.clearInterval(uhr);
  }, [stand?.arbeitet, lade]);

  const zahlen = tageszahlen(stand?.agenten ?? []);
  const kachel = (was: string, wert: number, klein: string) => (
    <div className="kachel" key={was}><span className="was">{was}</span><span className="wert">{wert}</span><span className="klein">{klein}</span></div>
  );
  return (
    <main className="seite mitleiste weit agentenseite">
      <div className="kopfzeile">
        <span className="etikett">{stand?.arbeitet ? "Es wird gearbeitet" : "Alles ruhig"}</span>
      </div>
      <div className="titelblock">
        <h1 className="links">Agenten</h1>
        <p className="leise">Was Obtru im Hintergrund wirklich tut, Schritt für Schritt aus dem Programm, nicht aus einer Erzählung der KI.</p>
      </div>
      <div className="kacheln drei">
        {kachel("Erledigt heute", zahlen.erledigt, "Läufe aller Agenten")}
        {kachel("Braucht dich", mails, "Entwürfe vom Schreib-Agenten")}
        {kachel("Fehler heute", zahlen.fehler, zahlen.letzter ? `zuletzt ${vorKurzem(zahlen.letzter.wann)} (${zahlen.letzter.agent})` : "keine")}
      </div>
      {stand && stand.plaene.length > 0 && (
        <section className="spalte eng">
          <h2 className="etikett">Pläne aus dem Gespräch</h2>
          {stand.plaene.map((plan) => {
            const jetzt = plan.schritte.findIndex((s) => s.status === "laeuft");
            return (
              <div className={`karte spalte plan${plan.status === "laeuft" ? " aktiv" : ""}`} key={plan.id}>
                <div className="kartenkopf">
                  <span className="leise">„{plan.auftrag}“ · {vorKurzem(plan.erstellt_am)}</span>
                  {plan.status === "laeuft" && jetzt >= 0 && <span className="chip gold">läuft · Schritt {jetzt + 1} von {plan.schritte.length}</span>}
                  {plan.status === "fehler" && <span className="chip warn">Fehler</span>}
                </div>
                <ol className="planschritte">
                  {plan.schritte.map((schritt, nr) => (
                    <li key={nr} className={schritt.status}>
                      <span className="zeichen" aria-label={schritt.status}>{ZEICHEN[schritt.status]}</span>
                      <span><strong>{schritt.titel}</strong>{schritt.ergebnis && <span>{schritt.ergebnis}</span>}</span>
                    </li>
                  ))}
                </ol>
              </div>
            );
          })}
        </section>
      )}
      <h2 className="etikett">Deine Agenten</h2>
      <div className="agentenraster">
        {stand?.agenten.map((agent) => <AgentKarte agent={agent} key={agent.id} schluessel={schluessel} neu={lade} />)}
      </div>
    </main>
  );
}

/** Eine Karte je Agent: was er jetzt tut oder zuletzt tat, darunter sein Verlauf. */
function AgentKarte({ agent, schluessel, neu }: { agent: Agent; schluessel: string; neu: () => void }) {
  const lauf = agent.laeuft[0];
  const zuletzt = agent.zuletzt[0];
  const kaputt = !lauf && zuletzt?.status === "fehler";
  return (
    <section className={`karte spalte agent${lauf ? " aktiv" : ""}${kaputt ? " kaputt" : ""}`}>
      <div className="agentkopf">
        <span className="symbol" aria-hidden="true">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">{SYMBOL[agent.id]}</svg>
        </span>
        <div><h2>{agent.name}</h2><span className="leise">{agent.beschreibung}</span></div>
        <span className={`chip ${lauf ? "gruen" : kaputt ? "warn" : "grau"}`}>{lauf ? "läuft" : kaputt ? "Fehler" : "bereit"}</span>
      </div>
      {lauf ? (
        <div className="agentjetzt">
          <small>Jetzt</small>
          <strong>{lauf.aufgabe}</strong>
          <span>{lauf.schritt || "Fängt an …"}</span>
          {prozent(lauf) != null && <div className="balken" role="progressbar" aria-valuenow={prozent(lauf) ?? 0} aria-valuemin={0} aria-valuemax={100}>
            <span style={{ width: `${prozent(lauf)}%` }} /></div>}
          <span className="knopfzeile"><span className="leise">läuft seit {dauer(lauf.begonnen_am, null)}</span>
            <StoppKnopf schluessel={schluessel} laufId={lauf.id} fertig={neu} /></span>
        </div>
      ) : zuletzt && (
        <div className="agentjetzt">
          <small>Zuletzt · {vorKurzem(zuletzt.beendet_am ?? zuletzt.begonnen_am)}</small>
          <span className={zuletzt.status === "fehler" ? "fehler" : ""}>{zuletzt.status === "fehler" ? zuletzt.fehler : zuletzt.ergebnis || zuletzt.aufgabe}</span>
        </div>
      )}
      <div className="agentzahlen">
        <div><b>{agent.heute?.fertig ?? 0}</b><span>erledigt heute</span></div>
        <div><b>{agent.heute?.fehler ?? 0}</b><span>Fehler heute</span></div>
      </div>
      {agent.zuletzt.length > 0 ? (
        <ul className="agentverlauf">
          {agent.zuletzt.map((l) => (
            <li key={l.id} className={l.status === "fehler" ? "fehlerhaft" : ""}>
              <span className="wann">{vorKurzem(l.beendet_am ?? l.begonnen_am)}</span>
              <span className="was"><strong>{l.aufgabe}</strong><span>{l.status === "fehler" ? `Fehler: ${l.fehler}` : l.ergebnis}</span></span>
              <span className="wann">{dauer(l.begonnen_am, l.beendet_am)}</span>
            </li>
          ))}
        </ul>
      ) : !lauf && <span className="leise">Noch nichts getan.</span>}
    </section>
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
