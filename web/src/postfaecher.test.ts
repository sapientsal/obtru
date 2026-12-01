import { expect, test } from "vitest";

import { ausPostfach } from "./MailEntwurf";
import { fachTitel } from "./WeiterePostfaecher";

test("Wie ein Postfach heißt", () => {
  expect(fachTitel({ bezeichnung: "Vertrieb", email: "vertrieb@firma.de", privat: false })).toBe("Vertrieb");
  expect(fachTitel({ bezeichnung: "", email: "salem@privat.de", privat: true })).toBe("salem@privat.de · privat");
});

test("Aus welchem Postfach ein Entwurf hinausgeht", () => {
  expect(ausPostfach({ postfach: "Geschäftlich", postfach_privat: false, antwort: false }, 1)).toBe("");
  expect(ausPostfach({ postfach: "Geschäftlich", postfach_privat: false, antwort: false }, 2)).toBe("Geht aus dem Postfach „Geschäftlich“.");
  expect(ausPostfach({ postfach: "Privat", postfach_privat: true, antwort: true }, 3)).toBe("Geht aus dem Postfach „Privat“ (privat), weil die Mail dort ankam.");
  expect(ausPostfach({ postfach: "", postfach_privat: false, antwort: false }, 2)).toBe("");
});
