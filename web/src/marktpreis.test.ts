import { expect, test } from "vitest";

import { abstandFarbe, abstandText } from "./Marktpreis";

test("Abstand zum Markt in Worten", () => {
  expect(abstandText(-26)).toBe("26 % unter Markt");
  expect(abstandText(3)).toBe("3 % über Markt");
  expect(abstandText(0)).toBe("wie der Markt");
  expect(abstandText(null)).toBe("–");
});

test("Farbe: günstig grün, teuer rot", () => {
  expect(abstandFarbe(-26)).toBe("gut");
  expect(abstandFarbe(-2)).toBe("");
  expect(abstandFarbe(8)).toBe("warn");
  expect(abstandFarbe(undefined)).toBe("leise");
});
