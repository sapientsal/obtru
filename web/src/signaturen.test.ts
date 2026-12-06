import { expect, test } from "vitest";
import { signaturLage } from "./Signaturen";

test("zu jeder Lage der Signatur steht ein klarer Satz", () => {
  expect(signaturLage({ status: "vorschlag", dienst: "outlook" })).toContain("Soll ich es so anhängen?");
  expect(signaturLage({ status: "bestaetigt", dienst: "gmail" })).toContain("Hängt an jeder Mail");
  expect(signaturLage({ status: "keine", dienst: "gmail" })).toContain("Richte sie in Gmail ein");
  expect(signaturLage({ status: "offen", dienst: "outlook" })).toContain("samt Logo");
  expect(signaturLage({ status: "aus", dienst: "outlook" })).toContain("ohne Signatur");
});
