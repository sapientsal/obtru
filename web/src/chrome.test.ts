import { expect, test } from "vitest";

import { chromeStand } from "./Chrome";

test("Stand der Verbindung zu Chrome", () => {
  const geraet = { id: "1", name: "Chrome", gekoppelt_am: "", zuletzt_gesehen_am: null };
  expect(chromeStand(true, { geraete: [geraet], verbunden: true })).toContain("Verbunden.");
  expect(chromeStand(true, { geraete: [geraet], verbunden: false })).toContain("Aufträge warten");
  expect(chromeStand(true, { geraete: [], verbunden: false })).toContain("Ein Tipp verbindet");
  expect(chromeStand(false, null)).toContain("noch nicht eingerichtet");
});

test("Was nach dem Lesen auf der Karte steht", async () => {
  const { leseMeldung } = await import("./Chrome");
  expect(leseMeldung({ stand: "gelesen", antwort: "Der 911 kostet ab 128.700 Euro." })).toContain("128.700");
  expect(leseMeldung({ stand: "abgelehnt" })).toContain("Erlaubnis");
  expect(leseMeldung({ stand: "keine_seite" })).toContain("keine Seite offen");
  expect(leseMeldung({ stand: "getrennt" })).toContain("nicht verbunden");
  expect(leseMeldung({ stand: "fehler" })).toContain("nicht lesen");
});
