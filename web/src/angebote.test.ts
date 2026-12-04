import { expect, test } from "vitest";

import { passendeText, ueberblick } from "./Angebote";

test("Überblick über eine Liste in einer Zeile", () => {
  expect(ueberblick({ stueck: 76, marken: { Opel: 76 }, kraftstoff: { Petrol: 76 }, laender: { France: 76 }, preis_von: 7500, preis_bis: 11300,
    jahr_von: 2023, jahr_bis: 2025, km_von: 18000, km_bis: 50000 }))
    .toBe("76 Stück · Opel · Petrol · France · 7.500–11.300 € · EZ 2023–2025 · 18.000–50.000 km");
  expect(ueberblick({ stueck: 11, preis_von: 32300, preis_bis: 32300 })).toBe("11 Stück · 32.300 €");
});

test("Wie viele Händler passen", () => {
  expect(passendeText(0)).toContain("keinem Händler");
  expect(passendeText(1)).toBe("Passt zu 1 Händler.");
  expect(passendeText(23)).toBe("Passt zu 23 Händlern.");
});
