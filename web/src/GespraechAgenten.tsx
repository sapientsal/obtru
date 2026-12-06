import { useCallback, useEffect, useRef, useState } from "react";

import type { Agent, AgentenStand, AgentLauf } from "./Agenten";
import { AgentFigur } from "./Figur";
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
export function useGespraechsarbeit(schluessel: string, laeuft: boolean, mitPost = true) {
  const [stand, setStand] = useState<AgentenStand | null>(null);
  const [post, setPost] = useState<PostStand | null>(null);
  const bekannt = useRef<Set<string> | null>(null);
  const seit = useRef(Date.now() - 2000);
  // Sparsam fragen (Analyse vom 03.12.2026): Jede Anfrage beschäftigt den Server, der gleichzeitig zuhört und spricht.
  // Die Agenten sind billig und kommen oft; das Postfach ist teuer und kommt selten, am Arbeitsplatz gar nicht (dort lädt es der Stapel).
  const ladeAgenten = useCallback(() => { frage<AgentenStand>("/agenten", { schluessel }).then(setStand, () => undefined); }, [schluessel]);
  const ladePost = useCallback(() => {
    if (!mitPost) return;
    frage<PostStand>("/post", { schluessel }).then((neu) => {
      if (!bekannt.current) bekannt.current = new Set((neu.entwuerfe ?? []).map((e) => e.id));
      setPost(neu);
    }, () => undefined);
  }, [schluessel, mitPost]);
  const lade = useCallback(() => { ladeAgenten(); ladePost(); }, [ladeAgenten, ladePost]);
  useEffect(lade, [lade]);
  useEffect(() => {
    const agenten = window.setInterval(ladeAgenten, laeuft ? 2000 : 15000);
    const post = window.setInterval(ladePost, laeuft ? 6000 : 30000);
    return () => { window.clearInterval(agenten); window.clearInterval(post); };
  }, [laeuft, ladeAgenten, ladePost]);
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
            <AgentFigur art={a.id} zustand={a.laeuft.length ? "laeuft" : "bereit"} groesse={54} />
            <span className="name">{a.name.replace("-Agent", "")}</span>
          </span>
        ))}
      </div>
      {aktiv.map((a) => <p key={a.id} className="agenttut"><b>{a.name}</b> {a.laeuft[0].schritt || a.laeuft[0].aufgabe} …</p>)}
    </div>
  );
}

/** Was im Gespräch entstanden ist: fertige Schritte der Agenten und Mail-Entwürfe zum Ja, gleich hier. */
export function Ergebnisse({ schluessel, arbeit, ohneEntwuerfe = false }: { schluessel: string; arbeit: Arbeit; ohneEntwuerfe?: boolean }) {
  const bereit = ohneEntwuerfe ? [] : arbeit.entwuerfe.filter((e) => e.status !== "wird_geschrieben");
  if (!arbeit.fertig.length && !bereit.length) return null;
  return (
    <div className="ergebnisse">
      {arbeit.fertig.length > 0 && <span className="ergebniskopf">Erledigt</span>}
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

/** Was ein Agent an seinem Platz gerade zeigt: arbeitet er, eben fertig geworden, oder wartet er. */
export function platzLage(agent: Agent, fertig: { agent: string; lauf: AgentLauf }[], jetzt = Date.now()): { zustand: "laeuft" | "fertig" | "fehler" | "bereit"; text: string } {
  const lauf = agent.laeuft[0];
  if (lauf) return { zustand: "laeuft", text: lauf.schritt || lauf.aufgabe };
  const eben = fertig.find((f) => f.agent === agent.name);
  if (eben && jetzt - new Date(eben.lauf.beendet_am!).getTime() < 20000) {
    return eben.lauf.status === "fehler" ? { zustand: "fehler", text: eben.lauf.fehler } : { zustand: "fertig", text: eben.lauf.ergebnis || "Erledigt." };
  }
  return { zustand: "bereit", text: "bereit" };
}

/** Die Agenten an ihren Plätzen, unten am Arbeitsplatz. Wer arbeitet, wippt und sagt, was er tut. */
export function AgentenPlaetze({ agenten, fertig, oeffne }: { agenten: Agent[]; fertig: { agent: string; lauf: AgentLauf }[]; oeffne?: () => void }) {
  if (!agenten.length) return null;
  return (
    <div className="agentenplaetze" aria-label="Deine Agenten">
      {agenten.map((a) => {
        const { zustand, text } = platzLage(a, fertig);
        return (
          <button type="button" key={a.id} className={`agentenplatz ${zustand}`} onClick={oeffne} aria-label={`${a.name}: ${text}`}>
            <AgentFigur art={a.id} zustand={zustand} groesse={58} />
            <span className="wer"><b>{a.name.replace("-Agent", "")}</b><span className="was">{text}</span></span>
          </button>
        );
      })}
    </div>
  );
}
