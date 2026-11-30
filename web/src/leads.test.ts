import { expect, test } from "vitest";

import { gebietText, statusText } from "./Leads";

const stufen = { schnell: { name: "Schnell", kurz: "", kosten: "" }, gruendlich: { name: "Gründlich", kurz: "", kosten: "" } };

test("Gebiet eines Suchplans", () => {
  expect(gebietText({ regionen: ["Niedersachsen", "Hessen"], land: "Deutschland" })).toBe("Niedersachsen, Hessen");
  expect(gebietText({ regionen: [], land: "Deutschland" })).toBe("ganz Deutschland");
});

test("Status eines Suchplans", () => {
  expect(statusText({ status: "entwurf", stufe: null }, stufen)).toBe("Wartet auf dein Ja");
  expect(statusText({ status: "bestaetigt", stufe: "gruendlich" }, stufen)).toBe("Bestätigt · Gründlich");
});
