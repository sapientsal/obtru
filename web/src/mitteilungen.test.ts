import { expect, test } from "vitest";

import { ruheText } from "./Mitteilungen";

test("Ruhezeit als Satz", () => {
  expect(ruheText(21, 7)).toMatch(/^Von 21 bis 7 Uhr ist Ruhe\./);
  expect(ruheText(5, 5)).toBe("Keine Ruhezeit.");
});
