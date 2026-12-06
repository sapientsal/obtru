import { expect, test } from "vitest";

import { standText } from "./Rueckmeldungen";

test("Stand einer Rückmeldung in Worten", () => {
  expect(standText({ status: "neu", notiz: "" })).toBe("neu");
  expect(standText({ status: "erledigt", notiz: "Namen werden abgeglichen" })).toBe("behoben: Namen werden abgeglichen");
});
