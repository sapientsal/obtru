import { expect, test } from "vitest";

import { pruefeServer } from "./server";

const antwort = (ok: boolean, daten: unknown) =>
  (async () => ({ ok, json: async () => daten })) as unknown as typeof fetch;

test("online, wenn der Server ok meldet", async () => {
  expect(await pruefeServer(antwort(true, { status: "ok" }), "x")).toBe("online");
});

test("offline bei Fehlerantwort", async () => {
  expect(await pruefeServer(antwort(false, {}), "x")).toBe("offline");
});

test("offline, wenn der Server nicht erreichbar ist", async () => {
  const kaputt = (async () => {
    throw new Error("kein Netz");
  }) as unknown as typeof fetch;
  expect(await pruefeServer(kaputt, "x")).toBe("offline");
});
