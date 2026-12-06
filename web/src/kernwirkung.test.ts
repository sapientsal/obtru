import { expect, test } from "vitest";

import { balken, merke, type Messpunkt, pegelVor, punkte, wellen } from "./kernwirkung";

test("der Verlauf vergisst, was zu alt ist", () => {
  const verlauf: Messpunkt[] = [];
  merke(verlauf, 0, 0.1);
  merke(verlauf, 1, 0.5);
  merke(verlauf, 4, 0.9);
  expect(verlauf.map((m) => m.zeit)).toEqual([4]);
});

test("Lautstärke von vorhin", () => {
  const verlauf: Messpunkt[] = [{ zeit: 1, pegel: 0.2 }, { zeit: 2, pegel: 0.8 }, { zeit: 3, pegel: 0.4 }];
  expect(pegelVor(verlauf, 3, 0)).toBe(0.4);
  expect(pegelVor(verlauf, 3, 1)).toBe(0.8);
  expect(pegelVor(verlauf, 3, 9)).toBe(0.2);
  expect(pegelVor([], 3, 1)).toBe(0);
});

test("Wellen laufen nach außen und verblassen", () => {
  const alle = wellen(0.3, () => 1);
  expect(alle).toHaveLength(5);
  for (const welle of alle) {
    expect(welle.r).toBeGreaterThanOrEqual(40);
    expect(welle.r).toBeLessThanOrEqual(96);
  }
  const sortiert = [...alle].sort((a, b) => a.r - b.r);
  expect(sortiert[0].staerke).toBeGreaterThan(sortiert[4].staerke);
});

test("leise Stimme macht schwache Wellen", () => {
  expect(Math.max(...wellen(0.3, () => 0).map((w) => w.staerke))).toBeLessThan(0.13);
});

test("Balken schlagen mit der Stimme aus", () => {
  const still = balken(1, 0);
  const laut = balken(1, 1);
  expect(still).toHaveLength(48);
  expect(Math.max(...still.map((b) => b.laenge))).toBe(2.5);
  expect(Math.max(...laut.map((b) => b.laenge))).toBeGreaterThan(15);
});

test("Lichtpunkte bleiben zwischen Rand und Kern", () => {
  for (const p of punkte(2.7)) {
    const abstand = Math.hypot(p.x - 100, p.y - 100);
    expect(abstand).toBeGreaterThanOrEqual(42 - 0.01);
    expect(abstand).toBeLessThanOrEqual(90 + 0.01);
    expect(p.staerke).toBeGreaterThanOrEqual(0);
  }
});
