import { expect, test } from "vitest";

import { aktionText, vorKurzem, betrag, datum, dollar, frist, mitGrenze, plusTage, tagesgruss, vorWann, wochentag } from "./texte";

test("Datum in deutscher Schreibweise", () => {
  expect(datum("2026-12-10")).toBe("10.12.2026");
  expect(datum(null)).toBe("");
});

test("wie lange etwas her ist", () => {
  const jetzt = new Date(2026, 10, 26, 9, 0);
  expect(vorWann(new Date(2026, 10, 26, 0, 30).toISOString(), jetzt)).toBe("heute");
  expect(vorWann(new Date(2026, 10, 25, 23, 0).toISOString(), jetzt)).toBe("gestern");
  expect(vorWann(new Date(2026, 10, 23, 12, 0).toISOString(), jetzt)).toBe("vor 3 Tagen");
  expect(vorWann(new Date(2026, 9, 1, 12, 0).toISOString(), jetzt)).toBe("1.10.2026");
});

test("Fristen in Worten", () => {
  const heute = "2026-11-26";
  expect(wochentag(heute)).toBe("Donnerstag");
  expect(plusTage(heute, 1)).toBe("2026-11-27");
  expect(plusTage("2026-12-31", 1)).toBe("2027-01-01");
  expect(frist(null, heute)).toBeNull();
  expect(frist("2026-11-26", heute)).toEqual({ text: "heute", dringend: true });
  expect(frist("2026-11-27", heute)).toEqual({ text: "morgen", dringend: false });
  expect(frist("2026-12-01", heute)?.text).toBe("bis Dienstag");
  expect(frist("2026-12-24", heute)?.text).toBe("bis 24.12.");
  expect(frist("2026-11-25", heute)).toEqual({ text: "überfällig seit gestern", dringend: true });
  expect(frist("2026-11-20", heute)?.text).toBe("überfällig seit 6 Tagen");
});

test("Gruß zur Tageszeit", () => {
  expect([tagesgruss(7), tagesgruss(13), tagesgruss(21)]).toEqual(["Guten Morgen", "Guten Tag", "Guten Abend"]);
});

test("Geld und Verbrauch", () => {
  expect(dollar(1234)).toBe("12,34 $");
  expect(dollar(0)).toBe("0,00 $");
  expect(betrag(1400)).toBe("0,14 ct");
  expect(betrag(250_000)).toBe("25,0 ct");
  expect(betrag(3_500_000)).toBe("3,50 $");
  expect(betrag(null)).toBe("–");
  expect(mitGrenze(9, 10)).toBe("9 von 10");
  expect(mitGrenze(9, null)).toBe("9");
  expect(mitGrenze(120, 2000, dollar)).toBe("1,20 $ von 20,00 $");
});

test("wie lange ein Abruf her ist", () => {
  const jetzt = new Date("2026-11-26T12:00:00Z");
  const vor = (minuten: number) => new Date(jetzt.getTime() - minuten * 60_000).toISOString();
  expect([vorKurzem(vor(0), jetzt), vorKurzem(vor(12), jetzt), vorKurzem(vor(75), jetzt), vorKurzem(vor(200), jetzt)])
    .toEqual(["gerade eben", "vor 12 Minuten", "vor einer Stunde", "vor 3 Stunden"]);
  expect(vorKurzem(vor(3 * 24 * 60), jetzt)).toBe("vor 3 Tagen");
});

test("Aktionen im Protokoll lesbar", () => {
  expect(aktionText("mails_freigegeben")).toBe("Mails an Händler freigegeben");
  expect(aktionText("neue_sache")).toBe("Neue sache");
  expect(aktionText("aussprache", "auftraege", "fehler")).toBe("Gescheitert: Aussprache lernen");
});
