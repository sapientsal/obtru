import { expect, test } from "vitest";

import { schritte, type Vorgang } from "./Vorgaenge";

const basis: Vorgang = {
  id: "v1", status: "wartet", betreff: "Preisliste", an_name: "Tim", faellig_am: "2026-12-01", versuche: 0, hoechstens: 2,
  verlauf: [{ am: "2026-11-26", text: "Mail gesendet" }], entwurf_id: null,
};
const staende = (v: Vorgang) => schritte(v).map((s) => s.stand);

test("ein wartender Vorgang zeigt Frist und nächsten Schritt", () => {
  expect(schritte(basis).map((s) => s.text)).toEqual([
    "Mail gesendet · 26.11.2026", "Auf Antwort warten bis 01.12.2026", "Kommt nichts: Nachfassen (1. Mal) vorbereiten, du gibst frei"]);
  expect(staende(basis)).toEqual(["fertig", "laeuft", "wartet"]);
  expect(schritte({ ...basis, versuche: 2 })[2].text).toBe("Kommt nichts: aufhören und dir Bescheid sagen");
});

test("Entwurf zur Freigabe, erledigt und beendet", () => {
  expect(schritte({ ...basis, status: "entwurf", versuche: 1 })[1].text).toBe("Nachfassen (2. Mal) liegt bei „Braucht dein Ja“");
  const erledigt = { ...basis, status: "erledigt" as const, verlauf: [...basis.verlauf, { am: "2026-11-28", text: "Antwort von Tim" }] };
  expect(staende(erledigt)).toEqual(["fertig", "fertig"]);
  expect(schritte({ ...basis, status: "beendet" }).length).toBe(1);
});
