/** Adresse des Servers. Wird beim Bauen gesetzt, sonst die Test-Adresse. */
export const SERVER_ADRESSE: string =
  import.meta.env.VITE_SERVER_ADRESSE ?? "https://obtru-api.unfovia.com";

export type ServerStatus = "prueft" | "online" | "offline";

export type Konto = { id: string; email: string; name: string; rolle: string };
export type DemoKonto = { email: string; name: string; rolle: string; firma: string; status: string };
export type Anmeldung = { schluessel: string; konto: Konto };
export type Ich = {
  konto: Konto;
  firma: { id: string; name: string; status: string; laeuft_ab_am: string | null };
  demo?: boolean;
};

export type Freigabe = { id: string; werkzeug: string; titel: string; status: string };
export type Protokolleintrag = { id: number; zeit: string; modul: string; aktion: string; ergebnis: string };
export type Werkzeug = { name: string; beschreibung: string; art: string; braucht_freigabe: boolean };
export type Messwert = { wert: number; grenze: number | null; bewertung: string };
export type AdminFirma = {
  id: string;
  name: string;
  testfirma?: boolean;
  status: string;
  laeuft_ab_am: string | null;
  zugang_erlaubt: boolean;
  zugang_grund: string;
  konten: number;
  module: string[];
  letzte_aktion: string | null;
  verbrauch: { sprachminuten: Messwert; ki_aufrufe: Messwert; kosten_cent: Messwert };
};

/** Fehler mit einer Meldung, die man dem Nutzer zeigen kann. */
export class ServerFehler extends Error {
  constructor(
    public status: number,
    meldung: string,
  ) {
    super(meldung);
  }
}

type Optionen = { methode?: string; daten?: unknown; schluessel?: string; holen?: typeof fetch };

/** Eine Anfrage an den Server. Wirft ServerFehler mit deutscher Meldung. */
export async function frage<T>(pfad: string, optionen: Optionen = {}): Promise<T> {
  const { methode = "GET", daten, schluessel, holen = fetch } = optionen;
  const kopf: Record<string, string> = {};
  if (daten !== undefined) kopf["Content-Type"] = "application/json";
  if (schluessel) kopf["Authorization"] = `Bearer ${schluessel}`;
  let antwort: Response;
  try {
    antwort = await holen(`${SERVER_ADRESSE}${pfad}`, {
      method: methode,
      headers: kopf,
      body: daten === undefined ? undefined : JSON.stringify(daten),
    });
  } catch {
    throw new ServerFehler(0, "Der Server ist nicht erreichbar");
  }
  const inhalt = await antwort.json().catch(() => ({}));
  if (!antwort.ok) {
    const meldung = typeof inhalt?.detail === "string" ? inhalt.detail : "Das hat nicht geklappt";
    throw new ServerFehler(antwort.status, meldung);
  }
  return inhalt as T;
}

/** Schickt rohe Daten (Ton) an den Server. */
export async function sendeBytes<T>(pfad: string, daten: ArrayBuffer, schluessel: string): Promise<T> {
  return sendeRoh<T>(pfad, daten, "application/octet-stream", schluessel);
}

/** Schickt eine Datei oder ein Bild roh an den Server, mit ihrer Art. */
export async function sendeRoh<T>(pfad: string, daten: ArrayBuffer | Blob, typ: string, schluessel: string, methode = "PUT"): Promise<T> {
  const antwort = await fetch(`${SERVER_ADRESSE}${pfad}`, {
    method: methode, body: daten,
    headers: { "Content-Type": typ || "application/octet-stream", Authorization: `Bearer ${schluessel}` },
  }).catch(() => {
    throw new ServerFehler(0, "Der Server ist nicht erreichbar");
  });
  const inhalt = await antwort.json().catch(() => ({}));
  if (!antwort.ok) throw new ServerFehler(antwort.status, typeof inhalt?.detail === "string" ? inhalt.detail : "Das hat nicht geklappt");
  return inhalt as T;
}

/** Holt rohe Daten (Ton) vom Server. */
export async function holeBytes(pfad: string, schluessel: string): Promise<ArrayBuffer> {
  const antwort = await fetch(`${SERVER_ADRESSE}${pfad}`, { headers: { Authorization: `Bearer ${schluessel}` } });
  if (!antwort.ok) throw new ServerFehler(antwort.status, "Die Aufnahme ließ sich nicht laden");
  return antwort.arrayBuffer();
}

/** Holt ein Bild oder eine Datei mit Anmeldung und gibt eine Adresse zurück, die der Browser anzeigen kann. */
export async function holeAnsicht(pfad: string, schluessel: string): Promise<string> {
  const antwort = await fetch(`${SERVER_ADRESSE}${pfad}`, { headers: { Authorization: `Bearer ${schluessel}` } }).catch(() => {
    throw new ServerFehler(0, "Der Server ist nicht erreichbar");
  });
  if (!antwort.ok) throw new ServerFehler(antwort.status, "Die Datei ließ sich nicht laden");
  return URL.createObjectURL(await antwort.blob());
}

/** Fragt das Lebenszeichen des Servers ab. */
export async function pruefeServer(holen: typeof fetch = fetch): Promise<ServerStatus> {
  try {
    const daten = await frage<{ status?: string }>("/gesund", { holen });
    return daten.status === "ok" ? "online" : "offline";
  } catch {
    return "offline";
  }
}
