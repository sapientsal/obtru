import { expect, test } from "vitest";

import { istStille, kannRechnerTon, lautstaerke, mikrofonBelegt, rechneUm, zeichenZurZeit, zu16Bit } from "./ton";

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

test("Ton des Rechners geht nur am Rechner in Chrome oder Edge", () => {
  const teilen = { getDisplayMedia: () => undefined };
  const chrome = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0 Safari/537.36";
  const safari = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15";
  const handy = "Mozilla/5.0 (Linux; Android 15) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0 Mobile Safari/537.36";
  expect(kannRechnerTon({ userAgent: chrome, mediaDevices: teilen })).toBe(true);
  expect(kannRechnerTon({ userAgent: chrome })).toBe(false);
  expect(kannRechnerTon({ userAgent: safari, mediaDevices: teilen })).toBe(false);
  expect(kannRechnerTon({ userAgent: handy, mediaDevices: teilen })).toBe(false);
});

test("Stille ist kein Signal, leises Rauschen schon", () => {
  expect(istStille(0)).toBe(true);
  expect(istStille(0.0001)).toBe(true);
  expect(istStille(0.002)).toBe(false);
});

test("Mikrofon belegt, etwa durch einen Anruf", () => {
  expect(mikrofonBelegt(true, "running", null)).toBe(true);            // iOS hat die Spur stumm geschaltet
  expect(mikrofonBelegt(false, "interrupted", null)).toBe(true);       // Safari hat den Ton der Seite unterbrochen
  expect(mikrofonBelegt(false, "running", 0)).toBe(true);              // gar kein Signal
  expect(mikrofonBelegt(false, "running", 0.01)).toBe(false);          // ein offenes Mikrofon rauscht immer ein wenig
  expect(mikrofonBelegt(false, "running", null)).toBe(false);
});
