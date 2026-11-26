/** Adresse des Servers. Wird beim Bauen gesetzt, sonst die Test-Adresse. */
export const SERVER_ADRESSE: string =
  import.meta.env.VITE_SERVER_ADRESSE ?? "https://obtru-api.unfovia.com";

export type ServerStatus = "prueft" | "online" | "offline";

/** Fragt das Lebenszeichen des Servers ab. */
export async function pruefeServer(
  holen: typeof fetch = fetch,
  adresse: string = SERVER_ADRESSE,
): Promise<ServerStatus> {
  try {
    const antwort = await holen(`${adresse}/gesund`);
    if (!antwort.ok) return "offline";
    const daten: { status?: string } = await antwort.json();
    return daten.status === "ok" ? "online" : "offline";
  } catch {
    return "offline";
  }
}
