import { expect, test } from "vitest";

import { lautstaerke, rechneUm, zeichenZurZeit, zu16Bit } from "./ton";

test("gleiche Abtastrate bleibt unverändert", () => {
  const werte = new Float32Array([0.1, 0.2]);
  expect(rechneUm(werte, 16000, 16000)).toBe(werte);
});

test("von 48.000 auf 16.000 bleibt ein Drittel der Werte", () => {
  const werte = new Float32Array(480).map((_, i) => i / 480);
  const ergebnis = rechneUm(werte, 48000, 16000);
  expect(ergebnis.length).toBe(160);
  expect(ergebnis[1]).toBeCloseTo(4 / 480); // Mittel aus den Werten 3, 4 und 5
});

test("Lautstärke", () => {
  expect(lautstaerke(new Float32Array([]))).toBe(0);
  expect(lautstaerke(new Float32Array([0.5, -0.5, 0.5, -0.5]))).toBeCloseTo(0.5);
});

test("gesprochene Buchstaben folgen dem Ton", () => {
  const stuecke = [{ beginn: 1, ende: 2, von: 0, bis: 10 }, { beginn: 2, ende: 4, von: 10, bis: 30 }];
  expect(zeichenZurZeit(stuecke, 0.5)).toBe(0);
  expect(zeichenZurZeit(stuecke, 1.5)).toBe(5);
  expect(zeichenZurZeit(stuecke, 3)).toBe(20);
  expect(zeichenZurZeit(stuecke, 9)).toBe(30);
});

test("16-Bit-Werte mit Begrenzung", () => {
  expect(Array.from(zu16Bit(new Float32Array([0, 1, -1, 2, -2, 0.5])))).toEqual([0, 32767, -32768, 32767, -32768, 16383]);
});
