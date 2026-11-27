import { expect, test } from "vitest";

import type { Anfrage } from "./Portal";
import { frische } from "./PortalAntworten";

const anfrage = (id: string, status: Anfrage["status"], vorStunden: number): Anfrage => ({
  id, portal: "crm", frage: "?", status, schritt: "", antwort: "", quelle: "", fehler: "",
  erstellt_am: new Date(Date.UTC(2026, 10, 27, 12) - vorStunden * 3600_000).toISOString(),
});

test("Heute zeigt nur Laufendes und Antworten der letzten 24 Stunden, höchstens vier", () => {
  const jetzt = Date.UTC(2026, 10, 27, 12);
  expect(frische([anfrage("a", "fertig", 1), anfrage("b", "fertig", 30), anfrage("c", "laeuft", 30)], jetzt).map((a) => a.id)).toEqual(["a", "c"]);
  expect(frische(["1", "2", "3", "4", "5"].map((id) => anfrage(id, "fertig", 1)), jetzt)).toHaveLength(4);
});
