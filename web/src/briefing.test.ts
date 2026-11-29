import { expect, test } from "vitest";

import { dauerText, ordne } from "./Briefing";

test("wie lange das Vorlesen dauert", () => {
  expect(dauerText("Guten Morgen.")).toBe("ca. 10 Sek.");
  expect(dauerText(Array(78).fill("Wort").join(" "))).toBe("ca. 30 Sek.");
  expect(dauerText(Array(200).fill("Wort").join(" "))).toBe("ca. 1 Min.");
});

test("erst was zu tun ist, dann was gut zu wissen ist", () => {
  const punkte = [{ bereich: "Agenten", text: "a", handeln: false }, { bereich: "Aufgaben", text: "b", handeln: true }, { bereich: "Alt", text: "c" }];
  expect(ordne(punkte)).toEqual({ tun: [punkte[1], punkte[2]], wissen: [punkte[0]] });
});
