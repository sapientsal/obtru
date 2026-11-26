export const ROLLEN: Record<string, string> = {
  inhaber: "Inhaber",
  fuehrungskraft: "Führungskraft",
  mitarbeiter: "Mitarbeiter",
};

export const STATUS: Record<string, string> = {
  demo: "Demo",
  test: "Test",
  aktiv: "Aktiv",
  gesperrt: "Gesperrt",
};

/** 2026-12-10 wird zu 10.12.2026 */
export function datum(iso: string | null): string {
  if (!iso) return "";
  const [jahr, monat, tag] = iso.split("-");
  return `${tag}.${monat}.${jahr}`;
}
