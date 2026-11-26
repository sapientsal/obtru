import { expect, test } from "vitest";

import { betrag, datum, dollar, mitGrenze, vorWann } from "./texte";

test("Datum in deutscher Schreibweise", () => {
  expect(datum("2026-12-10")).toBe("10.12.2026");
  expect(datum(null)).toBe("");
});

test("wie lange etwas her ist", () => {
  const jetzt = new Date(2026, 10, 26, 9, 0);
  expect(vorWann(new Date(2026, 10, 26, 0, 30).toISOString(), jetzt)).toBe("heute");
  expect(vorWann(new Date(2026, 10, 25, 23, 0).toISOString(), jetzt)).toBe("gestern");
  expect(vorWann(new Date(2026, 10, 23, 12, 0).toISOString(), jetzt)).toBe("vor 3 Tagen");
  expect(vorWann(new Date(2026, 9, 1, 12, 0).toISOString(), jetzt)).toBe("1.10.2026");
});

test("Geld und Verbrauch", () => {
  expect(dollar(1234)).toBe("12,34 $");
  expect(dollar(0)).toBe("0,00 $");
  expect(betrag(1400)).toBe("0,14 ct");
  expect(betrag(250_000)).toBe("25,0 ct");
  expect(betrag(3_500_000)).toBe("3,50 $");
  expect(betrag(null)).toBe("–");
  expect(mitGrenze(9, 10)).toBe("9 von 10");
  expect(mitGrenze(9, null)).toBe("9");
  expect(mitGrenze(120, 2000, dollar)).toBe("1,20 $ von 20,00 $");
});
