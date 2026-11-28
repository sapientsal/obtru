import { expect, test } from "vitest";

import { dauer, prozent } from "./Agenten";

test("Dauer eines Laufs", () => {
  expect(dauer("2026-11-28T10:00:00Z", "2026-11-28T10:00:12Z")).toBe("12 s");
  expect(dauer("2026-11-28T10:00:00Z", "2026-11-28T10:14:00Z")).toBe("14 min");
  expect(dauer("2026-11-28T10:00:00Z", "2026-11-28T11:30:00Z")).toBe("1,5 h");
  expect(dauer("2026-11-28T10:00:00Z", null, new Date("2026-11-28T10:00:30Z"))).toBe("30 s");
});

test("Fortschritt in Prozent", () => {
  expect(prozent({ fortschritt: 25, gesamt: 101 })).toBe(25);
  expect(prozent({ fortschritt: null, gesamt: null })).toBeNull();
  expect(prozent({ fortschritt: 3, gesamt: 0 })).toBeNull();
});
