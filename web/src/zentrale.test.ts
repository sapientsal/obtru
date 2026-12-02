import { expect, test } from "vitest";

import { vorn } from "./Briefing";
import { zahlen } from "./Zentrale";

test("nur „Braucht dein Ja“ leuchtet, und nur wenn etwas wartet", () => {
  const ruhig = zahlen({ ja: 0, mails: 2, termine: 0, faellig: 1 });
  expect(ruhig.map((z) => z.wichtig)).toEqual([false, false, false, false]);
  expect(ruhig[2].klein).toBe("freier Tag");
  expect(ruhig[3].klein).toBe("Aufgabe");
  const wartet = zahlen({ ja: 3, mails: 0, termine: 1, faellig: 0 });
  expect(wartet[0]).toMatchObject({ id: "ja", wert: 3, wichtig: true, klein: "wartet auf dich" });
});

test("Rückfragen zum Gedächtnis stehen im Briefing nicht vorn", () => {
  const punkte = [
    { bereich: "Gedächtnis", text: "Stimmt noch?" },
    { bereich: "Termine und Mails", text: "gut zu wissen", handeln: false },
    { bereich: "Termine und Mails", text: "2 Mails warten" },
  ];
  expect(vorn(punkte).map((p) => p.text)).toEqual(["2 Mails warten", "gut zu wissen"]);
});

test("oben auf dem Stapel bleibt die gemerkte Karte; ist sie weg, rückt die nächste an ihre Stelle", async () => {
  const { obenauf } = await import("./Stapel");
  const karten = [{ id: "a" }, { id: "b" }, { id: "c" }];
  expect(obenauf(karten, "b", 0)).toBe(1);
  expect(obenauf([{ id: "a" }, { id: "c" }], "b", 1)).toBe(1);          // b erledigt: c rückt nach
  expect(obenauf([{ id: "a" }], "c", 2)).toBe(0);
  expect(obenauf([], null, 0)).toBe(0);
});

test("ein Agent zeigt an seinem Platz, was er tut, und freut sich kurz, wenn er fertig ist", async () => {
  const { platzLage } = await import("./GespraechAgenten");
  const jetzt = new Date("2026-12-02T10:00:20Z").getTime();
  const lauf = (beendet: string | null, status = "fertig") => ({ id: "l", agent: "schreib", aufgabe: "Mail schreiben", status, schritt: "Schreibe die Mail an Omar",
    fortschritt: null, gesamt: null, ergebnis: "Der Entwurf liegt bereit.", fehler: "Kein Zugang", begonnen_am: "", beendet_am: beendet }) as never;
  const agent = { id: "schreib", name: "Schreib-Agent", beschreibung: "", laeuft: [], zuletzt: [] };
  expect(platzLage({ ...agent, laeuft: [lauf(null, "laeuft")] }, [], jetzt)).toEqual({ zustand: "laeuft", text: "Schreibe die Mail an Omar" });
  expect(platzLage(agent, [{ agent: "Schreib-Agent", lauf: lauf("2026-12-02T10:00:10Z") }], jetzt)).toEqual({ zustand: "fertig", text: "Der Entwurf liegt bereit." });
  expect(platzLage(agent, [{ agent: "Schreib-Agent", lauf: lauf("2026-12-02T09:59:00Z") }], jetzt).zustand).toBe("bereit");
  expect(platzLage(agent, [{ agent: "Schreib-Agent", lauf: lauf("2026-12-02T10:00:15Z", "fehler") }], jetzt)).toEqual({ zustand: "fehler", text: "Kein Zugang" });
});
