import { expect, test } from "vitest";

import { dauer, lageText, prozent, tageszahlen } from "./Agenten";

test("Dauer eines Laufs", () => {
  expect(dauer("2026-11-28T10:00:00Z", "2026-11-28T10:00:12Z")).toBe("12 s");
  expect(dauer("2026-11-28T10:00:00Z", "2026-11-28T10:14:00Z")).toBe("14 min");
  expect(dauer("2026-11-28T10:00:00Z", "2026-11-28T11:30:00Z")).toBe("1,5 h");
  expect(dauer("2026-11-28T10:00:00Z", null, new Date("2026-11-28T10:00:30Z"))).toBe("30 s");
});

test("Fortschritt in Prozent", () => {
  expect(prozent({ fortschritt: 25, gesamt: 101 })).toBe(25);
  expect(prozent({ fortschritt: null, gesamt: null })).toBeNull();
  expect(prozent({ fortschritt: 3, gesamt: 0 })).toBeNull();
});

test("Lagezeile auf Heute", () => {
  const lauf = { id: "1", agent: "browser", aufgabe: "Händler lesen", status: "laeuft" as const, schritt: "Öffne Zeile 37 von 101 …", fortschritt: 37,
    gesamt: 101, ergebnis: "", fehler: "", begonnen_am: "", beendet_am: null };
  const ruhig = { id: "post", name: "Post-Agent", beschreibung: "", laeuft: [], zuletzt: [] };
  expect(lageText([ruhig])).toBe("Agenten bereit");
  expect(lageText([ruhig, { ...ruhig, id: "browser", name: "Browser-Agent", laeuft: [lauf] }])).toBe("Browser-Agent: Öffne Zeile 37 von 101 …");
  expect(lageText([{ ...ruhig, laeuft: [lauf] }, { ...ruhig, name: "Schreib-Agent", laeuft: [lauf] }])).toBe("Post-Agent: Öffne Zeile 37 von 101 … · und 1 mehr");
});

test("Ein laufender Plan steht vorn in der Lagezeile", () => {
  const plan = { id: "p", auftrag: "", status: "laeuft" as const, erstellt_am: "", schritte: [
    { art: "listen_holen", titel: "Listen holen", status: "fertig" as const, ergebnis: "2 neue" },
    { art: "erinnern", titel: "Morgen erinnern", status: "laeuft" as const, ergebnis: "" }] };
  expect(lageText([], [plan])).toBe("Plan: Schritt 2 von 2 · Morgen erinnern");
});

test("Tageszahlen der Agenten", () => {
  const lauf = (status: "fertig" | "fehler", beendet: string) => ({ id: beendet, agent: "post", aufgabe: "", status, schritt: "", fortschritt: null,
    gesamt: null, ergebnis: "", fehler: "", begonnen_am: beendet, beendet_am: beendet });
  const agenten = [
    { id: "post", name: "Post-Agent", beschreibung: "", laeuft: [], zuletzt: [lauf("fehler", "2026-11-28T18:04:00Z")], heute: { fertig: 3, fehler: 0 } },
    { id: "browser", name: "Browser-Agent", beschreibung: "", laeuft: [], zuletzt: [lauf("fehler", "2026-11-29T06:00:00Z"), lauf("fertig", "2026-11-29T05:00:00Z")],
      heute: { fertig: 1, fehler: 1 } },
  ];
  expect(tageszahlen(agenten)).toEqual({ erledigt: 4, fehler: 1, letzter: { agent: "Browser-Agent", wann: "2026-11-29T06:00:00Z" } });
  expect(tageszahlen([])).toEqual({ erledigt: 0, fehler: 0, letzter: null });
});
