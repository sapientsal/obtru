import { expect, test } from "vitest";

import { teileAuszug } from "./Archiv";

test("Treffer im Auszug hervorheben", () => {
  expect(teileAuszug("Du: «Tim» bekommt die «Preisliste» bis Freitag")).toEqual([
    { text: "Du: ", treffer: false }, { text: "Tim", treffer: true }, { text: " bekommt die ", treffer: false },
    { text: "Preisliste", treffer: true }, { text: " bis Freitag", treffer: false }]);
  expect(teileAuszug("")).toEqual([]);
});
