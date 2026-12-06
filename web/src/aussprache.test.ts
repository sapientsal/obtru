import { expect, test } from "vitest";

import { herkunft } from "./Aussprache";

test("Woher eine Aussprache kommt", () => {
  expect(herkunft({ quelle: "person", wort: "BYD", gesagt: "Be Ypsilon De" })).toBe("so gewünscht");
  expect(herkunft({ quelle: "ki", wort: "BYD", gesagt: "Bi Wai Di" })).toBe("selbst gelernt, geprüft");
  expect(herkunft({ quelle: "ki", wort: "HubSpot", gesagt: "HubSpot" })).toBe("geprüft, passt so");
});
