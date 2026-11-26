/** Merkt sich den Sitzungsschlüssel im Browser, damit man angemeldet bleibt. */
const NAME = "obtru.schluessel";

export function liesSchluessel(): string | null {
  try {
    return localStorage.getItem(NAME);
  } catch {
    return null;
  }
}

export function merkeSchluessel(schluessel: string | null): void {
  try {
    if (schluessel) localStorage.setItem(NAME, schluessel);
    else localStorage.removeItem(NAME);
  } catch {
    /* Ohne Speicher bleibt man nur bis zum Neuladen angemeldet. */
  }
}
