import { expect, test } from "vitest";

import { frage, pruefeServer, ServerFehler } from "./server";

const antwort = (ok: boolean, daten: unknown, status = ok ? 200 : 400) =>
  (async () => ({ ok, status, json: async () => daten })) as unknown as typeof fetch;

test("online, wenn der Server ok meldet", async () => {
  expect(await pruefeServer(antwort(true, { status: "ok" }))).toBe("online");
});

test("offline bei Fehlerantwort", async () => {
  expect(await pruefeServer(antwort(false, {}))).toBe("offline");
});

test("offline, wenn der Server nicht erreichbar ist", async () => {
  const kaputt = (async () => {
    throw new Error("kein Netz");
  }) as unknown as typeof fetch;
  expect(await pruefeServer(kaputt)).toBe("offline");
  await expect(frage("/ich", { holen: kaputt })).rejects.toThrow("nicht erreichbar");
});

test("die Meldung des Servers wird weitergereicht", async () => {
  const holen = antwort(false, { detail: "Der Zugang dieser Firma ist gesperrt" }, 403);
  const fehler = (await frage("/ich", { holen }).catch((f) => f)) as ServerFehler;
  expect(fehler).toBeInstanceOf(ServerFehler);
  expect(fehler.status).toBe(403);
  expect(fehler.message).toBe("Der Zugang dieser Firma ist gesperrt");
});

test("Schlüssel und Daten werden mitgeschickt", async () => {
  let gesehen: RequestInit = {};
  const holen = (async (_adresse: string, init: RequestInit) => {
    gesehen = init;
    return { ok: true, status: 200, json: async () => ({}) };
  }) as unknown as typeof fetch;
  await frage("/abmelden", { methode: "POST", daten: { a: 1 }, schluessel: "geheim", holen });
  expect(gesehen.method).toBe("POST");
  expect(gesehen.body).toBe('{"a":1}');
  expect((gesehen.headers as Record<string, string>)["Authorization"]).toBe("Bearer geheim");
});
