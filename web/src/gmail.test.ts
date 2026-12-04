import { expect, test } from "vitest";

import { postfachText } from "./Gmail";

test("Schalter für das ganze Postfach", () => {
  expect(postfachText(false)).toBe("Obtru darf mein Gmail-Postfach lesen");
  expect(postfachText(true)).toBe("Obtru liest mein Gmail-Postfach");
});
