import { expect, test } from "vitest";

import { zaehle } from "./wartet";

const leer = { aufgaben: { aufgaben: [], sortiert: false }, wissen: { vorschlaege: [], darf_entscheiden: true, lernt: false }, meetings: { meetings: [] } };

test("nichts offen", () => {
  expect(zaehle(leer.aufgaben, leer.wissen, leer.meetings, [])).toEqual({ wartet: 0, arbeitet: false });
});

test("alles, was ein Ja braucht, wird zusammengezählt", () => {
  const aufgaben = { aufgaben: [{ status: "vorschlag" }, { status: "offen" }], sortiert: false };
  const wissen = { vorschlaege: [1, 2], darf_entscheiden: true, lernt: false };
  const meetings = { meetings: [{ status: "bereit", schritt: null }, { status: "wird_sortiert", schritt: null }, { status: "wird_sortiert", schritt: "sortieren" }, { status: "freigegeben", schritt: null }] };
  expect(zaehle(aufgaben, wissen, meetings, [1])).toEqual({ wartet: 6, arbeitet: true });
  expect(zaehle(aufgaben, { ...wissen, darf_entscheiden: false }, meetings, []).wartet).toBe(3);
});

test("Hintergrundarbeit nach einem Gespräch", () => {
  expect(zaehle({ aufgaben: [], sortiert: true }, leer.wissen, leer.meetings, []).arbeitet).toBe(true);
  expect(zaehle(leer.aufgaben, { ...leer.wissen, lernt: true }, leer.meetings, []).arbeitet).toBe(true);
});

test("Mail-Entwürfe: geschriebene arbeiten, gescheiterte warten", () => {
  const post = { entwuerfe: [{ status: "wird_geschrieben" }, { status: "fehler" }, { status: "offen" }] };
  expect(zaehle(leer.aufgaben, leer.wissen, leer.meetings, [1], post)).toEqual({ wartet: 2, arbeitet: true });
});
