import { expect, test } from "vitest";

import { adressen } from "./MailEntwurf";

test("Adressen aus einem Eingabefeld", () => {
  expect(adressen(" brandt@wobcom.de, tim@unfold.de;  jonas@x.de ")).toEqual(["brandt@wobcom.de", "tim@unfold.de", "jonas@x.de"]);
  expect(adressen("  ")).toEqual([]);
});
