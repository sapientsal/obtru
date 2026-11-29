import { expect, test } from "vitest";

import { nachBereichen } from "./Briefing";

test("Punkte des Briefings nach Bereichen", () => {
  expect(nachBereichen([{ bereich: "Aufgaben", text: "a" }, { bereich: "Agenten", text: "b" }, { bereich: "Aufgaben", text: "c" }]))
    .toEqual([["Aufgaben", ["a", "c"]], ["Agenten", ["b"]]]);
  expect(nachBereichen([])).toEqual([]);
});
