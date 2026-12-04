import { expect, test } from "vitest";

import { herkunftText } from "./Eintrag";

test("Herkunft und Zeit eines Eintrags", () => {
  const jetzt = new Date("2026-11-30T10:00:00");
  expect(herkunftText({ quelle: "Gespräch vom 28.11.2026", herkunft: "nebenbei", von: null, gilt_seit: "2026-11-28T09:00:00", erstellt_am: "x" }, jetzt))
    .toMatch(/^Gespräch vom 28\.11\.2026 · gilt seit /);
  expect(herkunftText({ quelle: "", herkunft: "gesagt", von: null, erstellt_am: "2026-11-30T08:00:00" }, jetzt)).toMatch(/^Von dir gesagt · gilt seit /);
  expect(herkunftText({ quelle: "x", herkunft: "gesagt", von: "Tim", erstellt_am: "2026-11-30T08:00:00" }, jetzt)).toMatch(/^Von Tim/);
});
