import { expect, test } from "vitest";

import { sortiert } from "./Anbieter";

test("Was leer ist oder klemmt, steht vorn", () => {
  const stand = [{ lage: "ok" as const, n: "A" }, { lage: "knapp" as const, n: "B" }, { lage: "leer" as const, n: "C" }, { lage: "fehlt" as const, n: "D" }, { lage: "fehler" as const, n: "E" }];
  expect(sortiert(stand).map((s) => s.n)).toEqual(["C", "E", "D", "B", "A"]);
  expect(stand[0].n).toBe("A");
});
