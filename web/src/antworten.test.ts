import { expect, test } from "vitest";

import { sortiert } from "./Antworten";

const a = (id: string, art: string, erledigt = false, erhalten_am = "2026-11-28T10:00:00Z") =>
  ({ id, haendler_name: id, von: "", betreff: "", auszug: "", art, zusammenfassung: "", erhalten_am, erledigt });

test("Interessierte vorn, Erledigtes hinten", () => {
  const liste = sortiert([a("abm", "abmelden"), a("alt", "interessiert", true), a("int", "interessiert"), a("fr", "frage"),
    a("int2", "interessiert", false, "2026-11-28T12:00:00Z")]);
  expect(liste.map((x) => x.id)).toEqual(["int2", "int", "fr", "abm", "alt"]);
});
