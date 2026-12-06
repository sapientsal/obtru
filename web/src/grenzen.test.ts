import { expect, test } from "vitest";

import { alsGrenzen } from "./Grenzen";

test("Felder werden zu Grenzen", () => {
  expect(alsGrenzen({ sprachminuten: "300", ki_aufrufe: "", kosten: "50" })).toEqual({ sprachminuten: 300, ki_aufrufe: null, kosten_cent: 5000 });
  expect(alsGrenzen({ sprachminuten: " ", ki_aufrufe: "2000", kosten: "19,99" })).toEqual({ sprachminuten: null, ki_aufrufe: 2000, kosten_cent: 1999 });
  expect(Number.isNaN(alsGrenzen({ sprachminuten: "viel", ki_aufrufe: "", kosten: "" }).sprachminuten)).toBe(true);
});
