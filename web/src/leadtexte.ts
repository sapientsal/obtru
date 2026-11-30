/** Formen und kleine Texte der Lead-Recherche (Entscheidung 041). */

export type Signal = { was: string; tage: number };
export type Sucher = { quellenart: string; wozu: string; anfragen: string[] };
export type Auftrag = {
  id: string; frage: string; status: string; stufe: string | null; erstellt_am: string; hinweise: string[]; ergebnis: string; kosten_mikro: number;
  auftrag: { ziel: string; sucht: string; land: string; regionen: string[]; signale: Signal[]; pflichtfelder: string[]; ausschluesse: string[] };
  plan: { sucher: Sucher[] };
};
export type Quelle = { url: string; titel: string; zitat: string; datum: string; geprueft: boolean };
export type Person = {
  id: string; name: string; rolle: string; abteilung: string; telefon: string; telefon_geprueft: boolean; email: string; email_stufe: string;
  name_geprueft: boolean; quelle_url: string; zitat: string; handy: string; handy_stand: string;
};
export type Fund = {
  id: string; auftrag_id: string; art: string; name: string; ort: string; website: string; signal: string; warum_jetzt: string;
  datum: string | null; quellen: Quelle[]; stufe: string; zentrale: string; zentrale_geprueft: boolean; gespraechseinstieg: string;
  kontakt_stand: string; kontakte: Person[]; auf_liste_seit: string | null; wiedervorlage: string | null; anruf_stand: string; frist: string | null;
};
export type Anruf = { id: string; ergebnis: string; notiz: string; erstellt_am: string };
export type Eintrag = Fund & { nummer: string; wen: string; versuche: number; letzter: Anruf | null; anrufe: Anruf[]; kontakt_alt: boolean };
export type Profil = { angebot: string; zielkunden: string; gebiet: string; ausschluesse: string };
export type Stand = {
  auftraege: Auftrag[]; funde: Fund[]; profil: Profil; quellenarten: Record<string, { ampel: string; name: string }>; felder: Record<string, string>;
  stufen: Record<string, { name: string; kurz: string; kosten: string }>; kontakt_kosten: string;
  anrufliste: { heute: Eintrag[]; spaeter: Eintrag[]; erledigt: Eintrag[] }; ergebnisse: Record<string, string>;
  gesperrt: { id: string; name: string; grund: string; erstellt_am: string }[];
  telefonanlage: { verbunden: boolean; name: string; agent: string }; handynummern: { an: boolean; kosten: string; anbieter: string; gefragt: number; gefunden: number };
};
export type Tue = (pfad: string, daten?: unknown, methode?: string) => Promise<boolean>;

const STATUS: Record<string, string> = { entwurf: "Wartet auf dein Ja", bestaetigt: "Bestätigt", laeuft: "Sucht gerade", fertig: "Fertig",
  fehler: "Hat nicht geklappt", gestoppt: "Gestoppt" };
export const STUFE: Record<string, [string, string]> = { belegt: ["Doppelt belegt", "gruen"], einfach: ["Einmal belegt", "gold"], vermutet: ["Nicht geprüft", "grau"] };
export const ENDE: Record<string, string> = { termin: "Termin vereinbart", kein_interesse: "Kein Interesse", gesperrt: "Nicht mehr anrufen" };

/** Wo gesucht wird, etwa „Niedersachsen, Hessen“ oder „ganz Deutschland“. */
export function gebietText(a: Pick<Auftrag["auftrag"], "regionen" | "land">): string {
  return a.regionen.length ? a.regionen.join(", ") : `ganz ${a.land}`;
}

/** Die Zeile unter dem Ziel, etwa „Bestätigt · Gründlich“. */
export function statusText(a: Pick<Auftrag, "status" | "stufe">, stufen: Stand["stufen"]): string {
  return [STATUS[a.status] ?? a.status, a.stufe ? stufen[a.stufe]?.name ?? a.stufe : ""].filter(Boolean).join(" · ");
}

/** Kosten in US-Dollar, etwa „0,42 $“, weil die Anbieter so abrechnen (wie auf der Kostenseite). */
export function kostenText(mikro: number): string {
  return `${(mikro / 1_000_000).toLocaleString("de-DE", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} $`;
}

/** Ein Tag als „20.11.2026“. */
export function tagText(iso: string | null): string {
  return iso ? iso.slice(0, 10).split("-").reverse().join(".") : "";
}

/** Der Bereich einer Adresse ohne „www.“. */
export function seiteVon(url: string): string {
  try { return new URL(url).hostname.replace(/^www\./, ""); } catch { return url; }
}

/** Wo die Quelle steht, etwa „stadtwerke-x.de · 20.11.2026“. */
export function quellenText(q: Pick<Quelle, "url" | "datum">): string {
  return `${seiteVon(q.url)} · ${tagText(q.datum) || "ohne Datum"}`;
}

/** Eine Nummer für den Verweis zum Anrufen: nur Ziffern und ein führendes Plus. */
export function telVerweis(nummer: string): string {
  const sauber = nummer.replace(/\(0\)/g, "").replace(/[^\d+]/g, "");
  return `tel:${sauber.startsWith("+") ? "+" + sauber.slice(1).replace(/\+/g, "") : sauber.replace(/\+/g, "")}`;
}

/** Woher die Daten stammen: Das sagt die Person beim ersten Gespräch (Art. 14 DSGVO). */
export function herkunft(f: Pick<Fund, "quellen" | "kontakte" | "website">): string {
  const seiten = [...f.kontakte.map((p) => p.quelle_url), ...f.quellen.map((q) => q.url)].filter(Boolean).map(seiteVon);
  const woher = [...new Set(seiten)].slice(0, 2).join(" und ") || f.website;
  const handy = f.kontakte.some((p) => p.handy) ? " Die Handynummer stammt von einem Datenanbieter." : "";
  return woher ? `Sag beim ersten Gespräch, woher du die Angaben hast: öffentlich von ${woher}.${handy}` : "";
}
