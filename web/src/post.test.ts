import { expect, test } from "vitest";

import { neuOhneWartende, terminZeit } from "./Post";

test("Neu im Postfach ohne Doppeltes und ohne Automatisches", () => {
  const neu = [{ id: "a", art: "persoenlich" }, { id: "b", art: "persoenlich" }, { id: "c", art: "automatisch" }, { id: "d", art: "rundschreiben" }];
  expect(neuOhneWartende(neu, [{ id: "b" }]).map((m) => m.id)).toEqual(["a", "d"]);
});

test("Uhrzeit eines Termins", () => {
  expect(terminZeit({ beginn: "2026-12-01T10:00:00", ende: "2026-12-01T11:00:00", ganztag: false })).toBe("10:00–11:00");
});
