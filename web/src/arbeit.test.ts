import { expect, test } from "vitest";

import { arbeitsgaenge } from "./Arbeit";

const meeting = (art: string, status: string, schritt: string | null) => ({ titel: "", art, status, schritt });
const staende = (gang: { schritte: { stand: string }[] }) => gang.schritte.map((s) => s.stand);

test("Meeting vor Ort: erst Stimmen, dann sortieren", () => {
  expect(staende(arbeitsgaenge([meeting("vor_ort", "wird_sortiert", "stimmen")], false, false)[0])).toEqual(["laeuft", "wartet", "wartet", "wartet"]);
  expect(staende(arbeitsgaenge([meeting("vor_ort", "wird_sortiert", "sortieren")], false, false)[0])).toEqual(["fertig", "fertig", "laeuft", "wartet"]);
});

test("Nacherzähltes, Gespräch und was nicht dazugehört", () => {
  const gaenge = arbeitsgaenge([meeting("nacherzaehlt", "wird_sortiert", "sortieren"), meeting("vor_ort", "bereit", null),
    meeting("vor_ort", "wird_sortiert", null)], true, false);
  expect(gaenge.map((g) => g.titel)).toEqual(["Sortiert das nacherzählte Meeting", "Wertet dein letztes Gespräch aus"]);
  expect(staende(gaenge[0])).toEqual(["fertig", "laeuft", "wartet"]);
  expect(staende(gaenge[1])).toEqual(["laeuft", "fertig"]);
  expect(arbeitsgaenge([], false, false)).toEqual([]);
});
