import { expect, test } from "vitest";

import { gebietText, kostenText, quellenText, statusText } from "./Leads";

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
