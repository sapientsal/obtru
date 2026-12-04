import { expect, test } from "vitest";

import { unterzeile } from "./Kontakte";

test("Zeile unter dem Namen", () => {
  expect(unterzeile({ rolle: "Händler", gehoert_zu: "", kurz: "Opel-Händler in Köln" })).toBe("Händler · Opel-Händler in Köln");
  expect(unterzeile({ rolle: "", gehoert_zu: "", kurz: "" })).toBe("");
});
