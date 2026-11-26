import { expect, test } from "vitest";

import { dauerText } from "./Mithoeren";

test("Dauer eines Meetings", () => {
  expect([dauerText(0), dauerText(59), dauerText(754), dauerText(5400)]).toEqual(["00:00", "00:59", "12:34", "90:00"]);
});
