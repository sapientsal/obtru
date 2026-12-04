/** Merkt sich den Sitzungsschlüssel im Browser, damit man angemeldet bleibt. */
export type Art = "konto" | "admin";
const NAMEN: Record<Art, string> = { konto: "obtru.schluessel", admin: "obtru.admin" };

export function liesSchluessel(art: Art = "konto"): string | null {
  try {
    return localStorage.getItem(NAMEN[art]);
  } catch {
    return null;
  }
}

export function merkeSchluessel(schluessel: string | null, art: Art = "konto"): void {
  try {
    if (schluessel) localStorage.setItem(NAMEN[art], schluessel);
    else localStorage.removeItem(NAMEN[art]);
  } catch {
    /* Ohne Speicher bleibt man nur bis zum Neuladen angemeldet. */
  }
}
