import { expect, test } from "vitest";

import { ergebnisSatz } from "./Pruefsatz";

test("Ergebnis des Prüfsatzes in einem Satz", () => {
  expect(ergebnisSatz({ bestanden: 10, anzahl: 12, kosten_mikro: 312_000 })).toBe("10 von 12 richtig, 0,31 $");
  expect(ergebnisSatz({ bestanden: 0, anzahl: 12, kosten_mikro: 0 })).toBe("0 von 12 richtig, 0,00 $");
});
