import { expect, test } from "vitest";

import { ausschnitt } from "./Unterschrift";

test("Ausschnitt um die Unterschrift, mit Rand und innerhalb der Fläche", () => {
  expect(ausschnitt({ links: 20, oben: 30, rechts: 200, unten: 90 }, 320, 160)).toEqual({ links: 12, oben: 22, rechts: 208, unten: 98 });
  expect(ausschnitt({ links: 2, oben: 1, rechts: 318, unten: 159 }, 320, 160)).toEqual({ links: 0, oben: 0, rechts: 320, unten: 160 });
  expect(ausschnitt({ links: 5, oben: 5, rechts: 6, unten: 6 }, 320, 160)).toBeNull();
  expect(ausschnitt(null, 320, 160)).toBeNull();
});
