import { expect, test } from "vitest";

import type { Agent, AgentLauf } from "./Agenten";
import { ebenFertig, neueEntwuerfe } from "./GespraechAgenten";

const lauf = (id: string, beendet: string | null): AgentLauf => ({
  id, agent: "post", aufgabe: "Im Postfach suchen", status: beendet ? "fertig" : "laeuft", schritt: "", fortschritt: null, gesamt: null,
  ergebnis: "2 Mails gefunden", fehler: "", begonnen_am: "2026-12-02T10:00:00Z", beendet_am: beendet,
});

test("nur Entwürfe aus diesem Gespräch erscheinen im Gespräch", () => {
  const alle = [{ id: "alt" }, { id: "neu" }];
  expect(neueEntwuerfe(alle, new Set(["alt"]))).toEqual([{ id: "neu" }]);
  expect(neueEntwuerfe(alle, null)).toEqual([]);            // noch nicht geladen: nichts zeigen, statt Altes als neu
});

test("eben fertig ist, was seit Gesprächsbeginn endete, neuestes zuerst", () => {
  const seit = new Date("2026-12-02T10:00:00Z").getTime();
  const agenten: Agent[] = [
    { id: "post", name: "Post-Agent", beschreibung: "", laeuft: [], zuletzt: [lauf("a", "2026-12-02T10:00:05Z"), lauf("alt", "2026-12-02T09:00:00Z")] },
    { id: "schreib", name: "Schreib-Agent", beschreibung: "", laeuft: [lauf("l", null)], zuletzt: [lauf("b", "2026-12-02T10:00:09Z")] },
  ];
  expect(ebenFertig(agenten, seit).map((e) => [e.agent, e.lauf.id])).toEqual([["Schreib-Agent", "b"], ["Post-Agent", "a"]]);
});
