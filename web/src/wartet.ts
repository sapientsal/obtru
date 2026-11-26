import { useCallback, useEffect, useState } from "react";

import { frage } from "./server";

type Aufgaben = { aufgaben: { status: string }[]; sortiert: boolean };
type Wissen = { vorschlaege: unknown[]; darf_entscheiden: boolean; lernt: boolean };
type Meetings = { meetings: { status: string; schritt: string | null }[] };
type Post = { entwuerfe?: { status: string }[] };
export type Lage = { wartet: number; arbeitet: boolean };

/** Wie viel auf ein Ja wartet und ob Obtru im Hintergrund arbeitet. Dieselbe Zählung wie auf der Seite Heute. */
export function zaehle(aufgaben: Aufgaben, wissen: Wissen, meetings: Meetings, freigaben: unknown[], post: Post = {}): Lage {
  const laufend = meetings.meetings.filter((m) => m.status === "wird_sortiert" && m.schritt).length;
  const haengend = meetings.meetings.filter((m) => m.status === "laeuft" || m.status === "fehler" || (m.status === "wird_sortiert" && !m.schritt)).length;
  const bereit = meetings.meetings.filter((m) => m.status === "bereit").length;
  const vorschlaege = aufgaben.aufgaben.filter((a) => a.status === "vorschlag").length;
  const regeln = wissen.darf_entscheiden ? wissen.vorschlaege.length : 0;
  const entwuerfe = post.entwuerfe ?? [];
  // Ein Entwurf, der auf das Ja wartet, steckt schon in den Freigaben. Gescheiterte haben keine offene Freigabe mehr.
  const gescheitert = entwuerfe.filter((e) => e.status === "fehler").length;
  const schreibt = entwuerfe.some((e) => e.status === "wird_geschrieben");
  return { wartet: haengend + bereit + vorschlaege + regeln + freigaben.length + gescheitert, arbeitet: laufend > 0 || aufgaben.sortiert || wissen.lernt || schreibt };
}

/** Hält die Lage aktuell: häufig, solange gearbeitet wird, sonst gemächlich. takt ändert sich bei jedem Seitenwechsel. */
export function useLage(schluessel: string | null, takt: unknown): Lage & { neu: () => void } {
  const [lage, setLage] = useState<Lage>({ wartet: 0, arbeitet: false });
  const lade = useCallback(() => {
    if (!schluessel) return;
    Promise.all([
      frage<Aufgaben>("/aufgaben", { schluessel }), frage<Wissen>("/gedaechtnis", { schluessel }),
      frage<Meetings>("/meetings", { schluessel }), frage<unknown[]>("/freigaben", { schluessel }), frage<Post>("/post", { schluessel }),
    ]).then(([aufgaben, wissen, meetings, freigaben, post]) => setLage(zaehle(aufgaben, wissen, meetings, freigaben, post)), () => undefined);
  }, [schluessel]);

  useEffect(() => {
    lade();
    // Nach einem Gespräch beginnt die Arbeit im Hintergrund erst einen Moment später. Deshalb kurz danach noch einmal.
    const nachher = window.setTimeout(lade, 2500);
    return () => window.clearTimeout(nachher);
  }, [lade, takt]);
  useEffect(() => {
    const uhr = window.setInterval(lade, lage.arbeitet ? 4000 : 30000);
    return () => window.clearInterval(uhr);
  }, [lade, lage.arbeitet]);
  return { ...lage, neu: lade };
}
