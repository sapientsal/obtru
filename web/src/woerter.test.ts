import { expect, test } from "vitest";

import { gesprocheneWoerter } from "./woerter";

const SATZ = ["Drei", "Dinge", "sind", "heute", "wichtig."];

test("am Anfang ist nichts gesprochen, am Ende alles", () => {
  expect(gesprocheneWoerter(SATZ, 0)).toBe(0);
  expect(gesprocheneWoerter(SATZ, 1)).toBe(5);
  expect(gesprocheneWoerter([], 0.5)).toBe(0);
});

test("in der Mitte etwa die Hälfte", () => {
  expect(gesprocheneWoerter(SATZ, 0.5)).toBe(2);
});

test("Werte außerhalb werden begrenzt", () => {
  expect(gesprocheneWoerter(SATZ, -1)).toBe(0);
  expect(gesprocheneWoerter(SATZ, 7)).toBe(5);
});
