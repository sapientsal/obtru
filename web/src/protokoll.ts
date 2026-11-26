import type { Protokolleintrag } from "./server";

export type Gruppe = { aktion: string; anzahl: number; zeit: string; id: number };

/** Fasst gleiche Einträge zusammen, die direkt aufeinander folgen: viermal „Antwort gegeben“ wird eine Zeile. */
export function fasseZusammen(eintraege: Protokolleintrag[]): Gruppe[] {
  const gruppen: Gruppe[] = [];
  for (const eintrag of eintraege) {
    const letzte = gruppen[gruppen.length - 1];
    if (letzte && letzte.aktion === eintrag.aktion) letzte.anzahl += 1;
    else gruppen.push({ aktion: eintrag.aktion, anzahl: 1, zeit: eintrag.zeit, id: eintrag.id });
  }
  return gruppen;
}
