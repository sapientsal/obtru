import { describe, expect, it } from "vitest";

import type { AgentLauf } from "./Agenten";
import { laufende } from "./Rahmen";

const lauf = (id: string): AgentLauf => ({
  id, agent: "post", aufgabe: "Listen holen", status: "laeuft", schritt: "", fortschritt: null, gesamt: null, ergebnis: "", fehler: "",
  begonnen_am: "2026-11-29T06:00:00Z", beendet_am: null,
});

describe("laufende", () => {
  it("nennt jeden laufenden Lauf mit dem Namen seines Agenten", () => {
    const stand = { arbeitet: true, agenten: [{ name: "Post-Agent", laeuft: [lauf("a"), lauf("b")] }, { name: "Browser-Agent", laeuft: [] }] };
    expect(laufende(stand).map((l) => `${l.agent}:${l.lauf.id}`)).toEqual(["Post-Agent:a", "Post-Agent:b"]);
  });

  it("ist leer, solange nichts geladen ist", () => {
    expect(laufende(null)).toEqual([]);
  });
});
