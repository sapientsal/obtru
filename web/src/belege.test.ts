import { expect, test } from "vitest";

import { groesseText } from "./Belege";

test("Größe eines Belegs in Worten", () => {
  expect(groesseText(300)).toBe("1 KB");
  expect(groesseText(145_000)).toBe("142 KB");
  expect(groesseText(1_400_000)).toBe("1,3 MB");
});
