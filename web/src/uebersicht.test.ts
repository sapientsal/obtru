import { describe, expect, it } from "vitest";

import type { Agent, AgentLauf } from "./Agenten";
import { agentZeile, kurzlage } from "./Uebersicht";

describe("kurzlage", () => {
  it("nennt nur, was es gibt, in Ein- und Mehrzahl", () => {
    expect(kurzlage({ wartet: 1, faellig: 2, antworten: 0, termine: 1 })).toBe("1 Sache braucht dein Ja, 2 Aufgaben sind heute fällig, 1 Termin heute.");
    expect(kurzlage({ wartet: 0, faellig: 0, antworten: 3, termine: 0 })).toBe("3 Händler haben geantwortet.");
  });

  it("sagt, wenn alles ruhig ist", () => {
    expect(kurzlage({ wartet: 0, faellig: 0, antworten: 0, termine: 0 })).toBe("Alles ruhig. Nichts wartet auf dich.");
  });
});

const lauf = (teil: Partial<AgentLauf>): AgentLauf => ({
  id: "1", agent: "post", aufgabe: "Listen holen", status: "fertig", schritt: "", fortschritt: null, gesamt: null, ergebnis: "", fehler: "",
  begonnen_am: new Date().toISOString(), beendet_am: new Date().toISOString(), ...teil,
});
const agent = (laeuft: AgentLauf[], zuletzt: AgentLauf[]): Agent => ({ id: "post", name: "Post-Agent", beschreibung: "", laeuft, zuletzt });

describe("agentZeile", () => {
  it("zeigt den laufenden Schritt mit Fortschritt", () => {
    expect(agentZeile(agent([lauf({ status: "laeuft", schritt: "Deal 37 von 101", fortschritt: 37, gesamt: 101 })], [])))
      .toEqual({ text: "Deal 37 von 101", zustand: "laeuft", wie: 37 });
  });

  it("zeigt sonst das letzte Ergebnis oder den Fehler", () => {
    expect(agentZeile(agent([], [lauf({ ergebnis: "2 neue Listen" })])).text).toMatch(/2 neue Listen$/);
    expect(agentZeile(agent([], [lauf({ status: "fehler", fehler: "Gmail nicht erreichbar" })])).zustand).toBe("fehler");
    expect(agentZeile(agent([], []))).toEqual({ text: "Noch nichts getan", zustand: "bereit", wie: null });
  });
});
