import { expect, test } from "vitest";

import { einladungsLink } from "./Einladen";

test("Einladungslink", () => {
  expect(einladungsLink("ab/c+d", "https://obtru.unfovia.com")).toBe("https://obtru.unfovia.com/?einladung=ab%2Fc%2Bd");
});
