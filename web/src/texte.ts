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
  gespraech: "Gespräch geführt",
  antwort: "Antwort gegeben",
  gelernt: "Gedächtnis gepflegt",
  erkannt: "Aufgaben herausgehört",
  angelegt: "Aufgabe angelegt",
  geaendert: "Geändert",
  geloescht: "Gelöscht",
  erledigt: "Aufgabe erledigt",
  wieder_offen: "Aufgabe wieder offen",
  vorschlag_angenommen: "Vorschlag angenommen",
  vorschlag_abgelehnt: "Vorschlag verworfen",
  sortiert: "Meeting sortiert",
  nacherzaehlt: "Meeting nacherzählt",
  meeting_freigegeben: "Meeting freigegeben",
  meeting_geloescht: "Meeting gelöscht",
  mitgehoert: "Meeting mitgehört",
  mitgedacht: "Mitgedacht",
  abgerufen: "Neue Mails eingeordnet",
  verbunden: "Postfach verbunden",
  getrennt: "Postfach getrennt",
  post: "Abruf des Postfachs",
  weggeraeumt: "Hinweis weggeräumt",
  aufgefallen: "Täglicher Lauf",
  eingeschaltet: "Anbindung eingeschaltet",
  ausgeschaltet: "Anbindung ausgeschaltet",
  abgemeldet: "Vom Portal abgemeldet",
  startseite: "Startseite des Portals gemerkt",
  aussprache_korrigiert: "Aussprache gelernt",
  aussprache_vergessen: "Aussprache vergessen",
  hoertest: "Hörtest gemacht",
  schiedsrichter: "Aussprache geprüft",
  stimme_uebernommen: "Stimme gewählt",
  einladung_eingeloest: "Einladung angenommen",
  einstellungen: "Einstellungen geändert",
  haendler_einstellungen: "Händler-Einstellungen geändert",
  liste_aufgenommen: "Angebotsliste aufgenommen",
  liste_geloescht: "Angebotsliste gelöscht",
  zugeordnet: "Liste den Händlern zugeordnet",
  gestoppt: "Agent angehalten",
  gesucht: "Im Internet nachgesehen",
  marktpreis_gestartet: "Marktpreise geprüft",
  mail_verworfen: "Mail an Händler verworfen",
  mails_freigegeben: "Mails an Händler freigegeben",
  entworfen: "Mail entworfen",
  gesendet: "Mail gesendet",
  verworfen: "Entwurf verworfen",
  gelesen: "Gelesen",
  im_blick: "Vorgang in den Blick genommen",
  vorgang_beendet: "Vorgang beendet",
  probe_gesendet: "Probe gesendet",
  aussprache_gelernt: "Aussprache gelernt",
  entwuerfe_geschrieben: "Mails an Händler geschrieben",
  briefing_geschrieben: "Briefing geschrieben",
  briefing_neu: "Briefing neu geschrieben",
  briefing_gehoert: "Briefing gehört",
  gemeldet: "Mitteilung gemeldet",
  geraet_angemeldet: "Gerät für Mitteilungen angemeldet",
  geraet_abgemeldet: "Gerät für Mitteilungen abgemeldet",
  lektionen: "Aus Korrekturen gelernt",
  aufgenommen: "Gespräch archiviert",
  uebernommen: "Vorschlag übernommen",
  vergessen: "Vergessen",
  karte_vergessen: "Karte vergessen",
  alle_geloescht: "Alle Gespräche gelöscht",
  beendet: "Eintrag beendet",
};

/** Die Hintergrundläufe (Modul „auftraege“). Das Protokoll hält sie fest, wenn einer scheitert. */
const LAEUFE: Record<string, string> = {
  post: "Postfach abrufen", portale: "Portale lesen", vertrieb: "Vertriebszahlen holen", angebote: "Listen holen",
  antworten: "Antworten der Händler holen", aussprache: "Aussprache lernen", aufgefallen: "Täglich hinschauen", haendler: "Händler lesen",
  briefing: "Briefing schreiben",
  lektionen: "Aus Korrekturen lernen",
};

/** Wie eine Aktion im Protokoll heißt. Unbekannte werden lesbar gemacht statt roh gezeigt, etwa „neue_sache“ als „Neue sache“. */
export function aktionText(aktion: string, modul = "", ergebnis = ""): string {
  if (modul === "auftraege") return `${ergebnis === "fehler" ? "Gescheitert" : "Hintergrund"}: ${LAEUFE[aktion] ?? aktion}`;
  const name = AKTIONEN[aktion];
  if (name) return name;
  const lesbar = aktion.replace(/_/g, " ");
  return lesbar.charAt(0).toUpperCase() + lesbar.slice(1);
}

export const HERKUNFT: Record<string, string> = {
  kennenlernen: "Aus dem Kennenlernen",
  nebenbei: "Nebenbei gelernt",
  gesagt: "Von dir gesagt",
  uebernommen: "Aus deinem früheren Text",
  getippt: "Von dir getippt",
  meeting: "Aus einem Meeting",
  korrektur: "Aus deinen Korrekturen",
};

/** Wie lange ein Zeitpunkt her ist, auf die Minute: gerade eben, vor 12 Minuten, vor 3 Stunden, sonst wie vorWann. */
export function vorKurzem(iso: string, jetzt: Date = new Date()): string {
  const minuten = Math.floor((jetzt.getTime() - new Date(iso).getTime()) / 60_000);
  if (minuten < 2) return "gerade eben";
  if (minuten < 60) return `vor ${minuten} Minuten`;
  if (minuten < 120) return "vor einer Stunde";
  if (minuten < 24 * 60) return `vor ${Math.floor(minuten / 60)} Stunden`;
  return vorWann(iso, jetzt);
}

/** Wie lange etwas her ist, in Worten: heute, gestern, vor 3 Tagen, sonst das Datum. */
export function vorWann(iso: string, jetzt: Date = new Date()): string {
  const tag = (d: Date) => Math.floor(new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime() / 86_400_000);
  const tage = tag(jetzt) - tag(new Date(iso));
  if (tage <= 0) return "heute";
  if (tage === 1) return "gestern";
  if (tage < 14) return `vor ${tage} Tagen`;
  return new Date(iso).toLocaleDateString("de-DE");
}

const WOCHENTAGE = ["Sonntag", "Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag"];

function alsTag(iso: string): number {
  const [jahr, monat, tag] = iso.slice(0, 10).split("-").map(Number);
  return Date.UTC(jahr, monat - 1, tag) / 86_400_000;
}

/** Der Wochentag zu einem Datum wie 2026-11-26. */
export function wochentag(iso: string): string {
  return WOCHENTAGE[new Date(alsTag(iso) * 86_400_000).getUTCDay()];
}

/** Ein Datum wie 2026-11-26 um einige Tage verschoben. */
export function plusTage(iso: string, tage: number): string {
  return new Date((alsTag(iso) + tage) * 86_400_000).toISOString().slice(0, 10);
}

/** Wie viele Tage von heute bis zu einem Datum sind. Negativ heißt: schon vorbei. */
export function tageBis(iso: string, heute: string): number {
  return alsTag(iso) - alsTag(heute);
}

/** Eine Frist in Worten: heute, morgen, bis Freitag, überfällig seit 2 Tagen. */
export function frist(iso: string | null, heute: string): { text: string; dringend: boolean } | null {
  if (!iso) return null;
  const tage = tageBis(iso, heute);
  if (tage < 0) return { text: tage === -1 ? "überfällig seit gestern" : `überfällig seit ${-tage} Tagen`, dringend: true };
  if (tage === 0) return { text: "heute", dringend: true };
  if (tage === 1) return { text: "morgen", dringend: false };
  if (tage < 7) return { text: `bis ${wochentag(iso)}`, dringend: false };
  const [, monat, tag] = iso.split("-");
  return { text: `bis ${Number(tag)}.${Number(monat)}.`, dringend: false };
}

/** Der Gruß zur Tageszeit. */
export function tagesgruss(stunde: number): string {
  return stunde < 11 ? "Guten Morgen" : stunde < 18 ? "Guten Tag" : "Guten Abend";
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
