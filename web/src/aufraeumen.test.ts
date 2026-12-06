import { expect, test } from "vitest";

import { knoepfe } from "./Aufraeumen";

test("Knöpfe zum Aufräumen: Obtrus Vorschlag steht vorn", () => {
  expect(knoepfe({ art: "veraltet", eintraege: [] }).map((k) => k.antwort)).toEqual(["stimmt", "vorbei"]);
  expect(knoepfe({ art: "abgelaufen", eintraege: [] })[1].text).toBe("Gilt nicht mehr");
  expect(knoepfe({ art: "doppelt", eintraege: [] }).map((k) => k.text)).toEqual(["Zusammenführen", "Getrennt lassen"]);
  expect(knoepfe({ art: "widerspruch", eintraege: [] }).map((k) => k.antwort)).toEqual(["erstes", "zweites", "lassen"]);
});
