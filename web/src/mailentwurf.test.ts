import { expect, test } from "vitest";

import { adressen } from "./MailEntwurf";

test("Adressen aus einem Eingabefeld", () => {
  expect(adressen(" brandt@wobcom.de, tim@unfold.de;  jonas@x.de ")).toEqual(["brandt@wobcom.de", "tim@unfold.de", "jonas@x.de"]);
  expect(adressen("  ")).toEqual([]);
});

test("später senden schlägt den nächsten Morgen um acht vor", async () => {
  const { spaeterVorschlag, geplantText } = await import("./MailEntwurf");
  expect(spaeterVorschlag(new Date(2026, 11, 6, 23, 30))).toBe("2026-12-07T08:00");
  expect(spaeterVorschlag(new Date(2026, 11, 7, 5, 0))).toBe("2026-12-07T08:00");
  expect(spaeterVorschlag(new Date(2026, 11, 31, 12, 0))).toBe("2027-01-01T08:00");
  expect(geplantText(new Date(2026, 11, 7, 8, 0).toISOString())).toMatch(/7\. Dez.*08:00 Uhr/);
});
