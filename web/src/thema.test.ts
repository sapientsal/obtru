import { expect, test } from "vitest";

import { anderes, liesThema } from "./thema";

test("ohne Wahl ist Obtru hell, gemerkt wird nur hell oder dunkel", () => {
  expect(liesThema({ getItem: () => null })).toBe("hell");
  expect(liesThema({ getItem: () => "dunkel" })).toBe("dunkel");
  expect(liesThema({ getItem: () => "bunt" })).toBe("hell");
  expect(liesThema({ getItem: () => { throw new Error("gesperrt"); } })).toBe("hell");
  expect(anderes("hell")).toBe("dunkel");
  expect(anderes("dunkel")).toBe("hell");
});
