import { expect, test } from "vitest";

import { alsFeld, jaText } from "./Termine";

test("Knopf für das Ja", () => {
  expect(jaText({ aktion: "anlegen", kalender: "outlook" })).toBe("Ja, eintragen");
  expect(jaText({ aktion: "absagen", kalender: "outlook" })).toBe("Ja, absagen");
  expect(jaText({ aktion: "aendern", kalender: "google" })).toBe("Ja, verschieben");
  expect(jaText({ aktion: "anlegen", kalender: "datei" })).toBe("In Kalender übernehmen");
});

test("Zeit für das Eingabefeld", () => {
  expect(alsFeld("2026-12-04T10:00:00")).toBe("2026-12-04T10:00");
});
