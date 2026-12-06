import { expect, test } from "vitest";

import { fasseZusammen } from "./protokoll";

const eintrag = (id: number, aktion: string) => ({ id, aktion, zeit: `2026-11-26T10:0${id}:00Z`, modul: "sprache", ergebnis: "ok" });

test("gleiche Einträge hintereinander werden eine Zeile", () => {
  const gruppen = fasseZusammen([eintrag(6, "antwort"), eintrag(5, "antwort"), eintrag(4, "antwort"), eintrag(3, "gespraech"), eintrag(2, "antwort")]);
  expect(gruppen.map((g) => [g.aktion, g.anzahl])).toEqual([["antwort", 3], ["gespraech", 1], ["antwort", 1]]);
  expect(gruppen[0].id).toBe(6);                  // Zeit und Kennung des neuesten Eintrags
  expect(fasseZusammen([])).toEqual([]);
});
