import { expect, test } from "vitest";

import { ort } from "./App";

test("wohin ein Ziel führt", () => {
  expect(ort("angebote")).toEqual({ vorn: "angebote" });
  expect(ort("leads")).toEqual({ vorn: "leads" });
  expect(ort("aufgaben")).toEqual({ reiter: "aufgaben" });
  expect(ort("unbekannt")).toEqual({ reiter: "heute" });
});
