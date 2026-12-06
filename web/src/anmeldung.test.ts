import { expect, test } from "vitest";

import { adminWeg } from "./Anmeldung";

test("Weg zur Admin-Seite", () => {
  expect(adminWeg({ mit_passwort: true, ohne_passwort: false })).toBe("passwort");
  expect(adminWeg({ mit_passwort: false, ohne_passwort: true })).toBe("knopf");
  expect(adminWeg({ mit_passwort: false, ohne_passwort: false })).toBe("keiner");
  expect(adminWeg(null)).toBe("keiner");
});
