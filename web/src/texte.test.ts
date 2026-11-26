import { expect, test } from "vitest";

import { datum } from "./texte";

test("Datum in deutscher Schreibweise", () => {
  expect(datum("2026-12-10")).toBe("10.12.2026");
  expect(datum(null)).toBe("");
});
