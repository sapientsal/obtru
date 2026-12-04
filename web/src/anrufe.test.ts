import { expect, test } from "vitest";

import { redeUrteil, wannText } from "./Anruf";
import { standText, type AnrufKurz } from "./Anrufe";
import { ort } from "./App";

const anruf = (mehr: Partial<AnrufKurz>): AnrufKurz => ({ id: "1", titel: "", status: "bereit", dauer_sekunden: 95, erstellt_am: "2026-12-04T10:00:00Z", auswertung: null, ...mehr });

test("Stand eines Anrufs in der Liste", () => {
  expect(standText(anruf({}))).toBe("wird ausgewertet");
  expect(standText(anruf({ status: "laeuft" }))).toBe("wird aufgenommen");
  expect(standText(anruf({ auswertung: { stand: "fertig", gesamt: 7, kunde: "Herr Brandt", ergebnis: "termin" } }))).toBe("7 von 10 · Termin steht");
  expect(standText(anruf({ auswertung: { stand: "fertig", gesamt: 0, kunde: "", ergebnis: "offen" } }))).toBe("offen");
  expect(standText(anruf({ auswertung: { stand: "zu_kurz", gesamt: null, kunde: "", ergebnis: "" } }))).toBe("zu kurz für eine Auswertung");
  expect(standText(anruf({ auswertung: { stand: "fehler", gesamt: null, kunde: "", ergebnis: "" } }))).toBe("Auswertung gescheitert");
});

test("Redeanteil in Worten", () => {
  expect(redeUrteil(undefined)).toBe("");
  expect(redeUrteil(88)).toContain("deutlich mehr");
  expect(redeUrteil(60)).toContain("etwas mehr");
  expect(redeUrteil(45)).toContain("Ausgewogen");
  expect(redeUrteil(20)).toContain("fast alles");
});

test("Eine Mitteilung führt zu den Anrufen", () => {
  expect(ort("anrufe")).toEqual({ vorn: "anrufe" });
});

test("Zeitpunkt eines Folgeschritts in Worten", () => {
  expect(wannText("2026-12-07T15:00")).toBe("Mo., 7.12., 15:00 Uhr");
  expect(wannText("2026-12-10")).toBe("Do., 10.12.");
  expect(wannText("bald")).toBe("bald");
});
