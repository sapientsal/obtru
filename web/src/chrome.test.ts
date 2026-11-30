import { expect, test } from "vitest";

import { chromeStand } from "./Chrome";

test("Stand der Verbindung zu Chrome", () => {
  const geraet = { id: "1", name: "Chrome", gekoppelt_am: "", zuletzt_gesehen_am: null };
  expect(chromeStand(true, { geraete: [geraet], verbunden: true })).toContain("Verbunden.");
  expect(chromeStand(true, { geraete: [geraet], verbunden: false })).toContain("Aufträge warten");
  expect(chromeStand(true, { geraete: [], verbunden: false })).toContain("Ein Tipp verbindet");
  expect(chromeStand(false, null)).toContain("noch nicht eingerichtet");
});
