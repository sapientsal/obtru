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
