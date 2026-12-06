import { expect, test } from "vitest";

import { gebietText, herkunft, kostenText, quellenText, statusText, telVerweis } from "./leadtexte";

const stufen = { schnell: { name: "Schnell", kurz: "", kosten: "" }, gruendlich: { name: "Gründlich", kurz: "", kosten: "" } };

test("Gebiet eines Suchplans", () => {
  expect(gebietText({ regionen: ["Niedersachsen", "Hessen"], land: "Deutschland" })).toBe("Niedersachsen, Hessen");
  expect(gebietText({ regionen: [], land: "Deutschland" })).toBe("ganz Deutschland");
});

test("Status eines Suchplans", () => {
  expect(statusText({ status: "entwurf", stufe: null }, stufen)).toBe("Wartet auf dein Ja");
  expect(statusText({ status: "bestaetigt", stufe: "gruendlich" }, stufen)).toBe("Bestätigt · Gründlich");
});

test("Quelle und Kosten eines Funds", () => {
  expect(quellenText({ url: "https://www.stadtwerke-beispiel.de/partner", datum: "2026-11-20" })).toBe("stadtwerke-beispiel.de · 20.11.2026");
  expect(quellenText({ url: "keine Adresse", datum: "" })).toBe("keine Adresse · ohne Datum");
  expect(kostenText(420_000)).toBe("0,42 $");
});

test("Nummer zum Antippen und Herkunft der Daten", () => {
  expect(telVerweis("+49 (0) 551 3010-25")).toBe("tel:+49551301025");
  expect(telVerweis("0551 / 30 10")).toBe("tel:05513010");
  const quelle = { url: "https://lokalblatt.de/a", titel: "", zitat: "", datum: "", geprueft: true };
  expect(herkunft({ quellen: [quelle], kontakte: [], website: "firma.de" })).toBe("Sag beim ersten Gespräch, woher du die Angaben hast: öffentlich von lokalblatt.de.");
  expect(herkunft({ quellen: [], kontakte: [], website: "" })).toBe("");
  const mitHandy = { quelle_url: "https://firma.de/team", handy: "+49 171 2345678" } as never;
  expect(herkunft({ quellen: [], kontakte: [mitHandy], website: "" })).toContain("öffentlich von firma.de. Die Handynummer stammt von einem Datenanbieter.");
});
