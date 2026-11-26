import { expect, test } from "vitest";

import { datum, euro, mitGrenze } from "./texte";

test("Datum in deutscher Schreibweise", () => {
  expect(datum("2026-12-10")).toBe("10.12.2026");
  expect(datum(null)).toBe("");
});

test("Geld und Verbrauch", () => {
  expect(euro(1234)).toBe("12,34 €");
  expect(euro(0)).toBe("0,00 €");
  expect(mitGrenze(9, 10)).toBe("9 von 10");
  expect(mitGrenze(9, null)).toBe("9");
  expect(mitGrenze(120, 2000, euro)).toBe("1,20 € von 20,00 €");
});
