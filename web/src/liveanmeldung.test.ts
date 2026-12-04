import { expect, test } from "vitest";

import { stelleImBild } from "./LiveAnmeldung";

test("Tippen im verkleinerten Bild wird zur Stelle im Browser auf dem Server", () => {
  expect(stelleImBild(160, 300, { left: 10, top: 100, width: 300, height: 400 })).toEqual({ x: 0.5, y: 0.5 });
  expect(stelleImBild(10, 100, { left: 10, top: 100, width: 300, height: 400 })).toEqual({ x: 0, y: 0 });
});
