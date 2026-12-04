import { expect, test } from "vitest";

import { suchprofil } from "./Haendler";

test("Suchprofil eines Händlers in einer Zeile", () => {
  expect(suchprofil({ marken: ["Opel", "Peugeot"], max_km: 50000, max_jahre: 3 })).toBe("Opel, Peugeot · bis 50.000 km · höchstens 3 Jahre");
  expect(suchprofil({ marken: [], max_km: null, max_jahre: null })).toBe("keine Marken");
});
