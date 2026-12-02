import { useCallback, useEffect, useRef, useState } from "react";

import { SYMBOL, type Agent, type AgentenStand, type AgentLauf } from "./Agenten";
import { MailEntwurf, type Entwurf } from "./MailEntwurf";
import type { PostStand } from "./Post";
import { frage } from "./server";

/** Entwürfe, die es beim Öffnen des Gesprächs noch nicht gab: Sie stammen aus diesem Gespräch. */
export function neueEntwuerfe<E extends { id: string }>(alle: E[], bekannt: Set<string> | null): E[] {
  return bekannt ? alle.filter((e) => !bekannt.has(e.id)) : [];
}

/** Was die Agenten seit Beginn des Gesprächs fertig gemacht haben, neueste zuerst. */
export function ebenFertig(agenten: Agent[], seit: number): { agent: string; lauf: AgentLauf }[] {
  return agenten.flatMap((a) => a.zuletzt.filter((l) => l.beendet_am && new Date(l.beendet_am).getTime() >= seit).map((lauf) => ({ agent: a.name, lauf })))
    .sort((a, b) => (a.lauf.beendet_am! < b.lauf.beendet_am! ? 1 : -1));
}

/** Lädt, was Agenten und Postfach während des Gesprächs tun. Im laufenden Gespräch in kurzem Takt. */
export function useGespraechsarbeit(schluessel: string, laeuft: boolean) {
  const [stand, setStand] = useState<AgentenStand | null>(null);
  const [post, setPost] = useState<PostStand | null>(null);
  const bekannt = useRef<Set<string> | null>(null);
  const seit = useRef(Date.now() - 2000);
  const lade = useCallback(() => {
    frage<AgentenStand>("/agenten", { schluessel }).then(setStand, () => undefined);
    frage<PostStand>("/post", { schluessel }).then((neu) => {
      if (!bekannt.current) bekannt.current = new Set((neu.entwuerfe ?? []).map((e) => e.id));
      setPost(neu);
    }, () => undefined);
  }, [schluessel]);
  useEffect(lade, [lade]);
  useEffect(() => {
    const uhr = window.setInterval(lade, laeuft ? 1500 : 6000);
    return () => window.clearInterval(uhr);
  }, [laeuft, lade]);
  const agenten = stand?.agenten ?? [];
  return { agenten, fertig: ebenFertig(agenten, seit.current), entwuerfe: neueEntwuerfe<Entwurf>(post?.entwuerfe ?? [], bekannt.current), postfaecher: post?.postfaecher, lade };
}

type Arbeit = ReturnType<typeof useGespraechsarbeit>;

/** Die Agenten im Gespräch: vier Zeichen in einer Reihe. Wer arbeitet, leuchtet, und darunter steht, was er gerade tut. */
export function AgentenReihe({ agenten }: { agenten: Agent[] }) {
  if (!agenten.length) return null;
  const aktiv = agenten.filter((a) => a.laeuft.length > 0);
  return (
    <div className="agentenreihe" role="status" aria-label="Was die Agenten gerade tun">
      <div className="zeichen">
        {agenten.map((a) => (
          <span key={a.id} className={`agentzeichen${a.laeuft.length ? " aktiv" : ""}`}>
            <span className="symbol" aria-hidden="true">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">{SYMBOL[a.id]}</svg>
            </span>
            <span className="name">{a.name.replace("-Agent", "")}</span>
          </span>
        ))}
      </div>
      {aktiv.map((a) => <p key={a.id} className="agenttut"><b>{a.name}</b> {a.laeuft[0].schritt || a.laeuft[0].aufgabe} …</p>)}
    </div>
  );
}

/** Was im Gespräch entstanden ist: fertige Schritte der Agenten und Mail-Entwürfe zum Ja, gleich hier. */
export function Ergebnisse({ schluessel, arbeit }: { schluessel: string; arbeit: Arbeit }) {
  const bereit = arbeit.entwuerfe.filter((e) => e.status !== "wird_geschrieben");
  if (!arbeit.fertig.length && !bereit.length) return null;
  return (
    <div className="ergebnisse">
      {arbeit.fertig.slice(0, 4).map(({ agent, lauf }) => (
        <p key={lauf.id} className={`erledigt${lauf.status === "fehler" ? " fehler" : ""}`}>
          <span aria-hidden="true">{lauf.status === "fehler" ? "!" : "✓"}</span>
          <span><b>{agent}</b> {lauf.status === "fehler" ? lauf.fehler : lauf.ergebnis || lauf.aufgabe}</span>
        </p>
      ))}
      {bereit.map((e) => (
        <MailEntwurf key={e.id + e.status + e.text + (e.postfach_id ?? "")} schluessel={schluessel} entwurf={e} postfaecher={arbeit.postfaecher} geaendert={arbeit.lade} />
      ))}
    </div>
  );
}
