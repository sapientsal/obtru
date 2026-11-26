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

export const AKTIONEN: Record<string, string> = {
  anmeldung: "Angemeldet",
  abmeldung: "Abgemeldet",
  freigabe_beantragt: "Freigabe angefragt",
  freigegeben: "Freigegeben",
  abgelehnt: "Abgelehnt",
  ausgefuehrt: "Ausgeführt",
  status_gesetzt: "Firmenstatus geändert",
};

export const HERKUNFT: Record<string, string> = {
  kennenlernen: "Aus dem Kennenlernen",
  nebenbei: "Nebenbei gelernt",
  gesagt: "Von dir gesagt",
  uebernommen: "Aus deinem früheren Text",
  getippt: "Von dir getippt",
};

/** Wie lange etwas her ist, in Worten: heute, gestern, vor 3 Tagen, sonst das Datum. */
export function vorWann(iso: string, jetzt: Date = new Date()): string {
  const tag = (d: Date) => Math.floor(new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime() / 86_400_000);
  const tage = tag(jetzt) - tag(new Date(iso));
  if (tage <= 0) return "heute";
  if (tage === 1) return "gestern";
  if (tage < 14) return `vor ${tage} Tagen`;
  return new Date(iso).toLocaleDateString("de-DE");
}

/** Uhrzeit wie 14:05 aus einem Zeitstempel. */
export function uhrzeit(iso: string): string {
  return new Date(iso).toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" });
}

/** 1234 Cent wird zu 12,34 $. Die Anbieter rechnen in US-Dollar ab. */
export function dollar(cent: number): string {
  return `${(cent / 100).toFixed(2).replace(".", ",")} $`;
}

/** Kleine Beträge in Millionstel Dollar: unter einem Dollar in Cent, sonst in Dollar. */
export function betrag(mikro: number | null): string {
  if (mikro === null) return "–";
  if (mikro < 1_000_000) return `${(mikro / 10_000).toFixed(mikro < 100_000 ? 2 : 1).replace(".", ",")} ct`;
  return dollar(mikro / 10_000);
}

/** Verbrauch mit Grenze, z. B. "9 von 10" oder "9" ohne Grenze. */
export function mitGrenze(wert: number, grenze: number | null, als: (zahl: number) => string = String): string {
  return grenze === null ? als(wert) : `${als(wert)} von ${als(grenze)}`;
}
