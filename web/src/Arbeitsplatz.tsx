import { useCallback, useEffect, useState, type ReactNode } from "react";

import { Arbeit, arbeitsgaenge } from "./Arbeit";
import { Aufgefallen } from "./Aufgefallen";
import type { AufgabenStand } from "./Aufgaben";
import { Belege } from "./Belege";
import { type Aufgabe as ChromeStand, ChromeAufgabe } from "./ChromeAufgabe";
import { Freigaben } from "./Freigaben";
import { MailEntwurf } from "./MailEntwurf";
import type { MeetingKurz } from "./MeetingKarte";
import { PortalAntworten } from "./PortalAntworten";
import type { PostStand } from "./Post";
import { type Karte, Stapel } from "./Stapel";
import { TerminVorschlaege, type TerminVorschlag } from "./Termine";
import { AngeboteJa, HaendlerKarte } from "./Uebersicht";
import { type Freigabe, frage } from "./server";
import { tageBis } from "./texte";
import type { Tageslage } from "./Zentrale";

type Wissen = { vorschlaege: { id: string; text: string; von: string | null }[]; darf_entscheiden: boolean; lernt: boolean };
type Stand = { aufgaben: AufgabenStand; wissen: Wissen; post: PostStand; meetings: MeetingKurz[]; freigaben: Freigabe[]; termine: TerminVorschlag[]; mails: number; chrome: ChromeStand | null };

/** Was heute zählt, aus dem geladenen Stand: für die Begrüßung in der Mitte. */
export function tageslage(stand: Pick<Stand, "aufgaben" | "post">, ja: number): Tageslage {
  const heute = stand.aufgaben.heute;
  const faellig = stand.aufgaben.aufgaben.filter((a) => a.status === "offen" && a.fuer.ich && a.faellig_am && tageBis(a.faellig_am, heute) <= 0).length;
  const termine = (stand.post.termine ?? []).filter((t) => t.beginn.slice(0, 10) <= heute && t.ende.slice(0, 10) >= heute).length;
  return { ja, mails: stand.post.mails_warten_auf_antwort?.length ?? 0, termine, faellig };
}

type Eigenschaften = {
  schluessel: string; takt: unknown; geaendert: () => void; lage: (lage: Tageslage) => void;
  /** Am Handy steht über dem Stapel die Begrüßung; am Mac steht sie in der Mitte. */
  kopf?: ReactNode;
  zuAufgaben: () => void; zumGedaechtnis: () => void; zumMeeting: (id: string) => void; zuAngeboten: () => void; sprechen: (frage?: string) => void;
};

/** Die rechte Seite des Arbeitsplatzes (Entscheidung 045): der Ja-Stapel und darunter, was sonst gerade läuft. */
export function Arbeitsplatz({ schluessel, takt, geaendert, lage, zuAufgaben, zumGedaechtnis, zumMeeting, zuAngeboten, sprechen, kopf }: Eigenschaften) {
  const [stand, setStand] = useState<Stand | null>(null);
  const lade = useCallback(() => {
    Promise.all([
      frage<AufgabenStand>("/aufgaben", { schluessel }), frage<Wissen>("/gedaechtnis", { schluessel }), frage<PostStand>("/post", { schluessel }),
      frage<{ meetings: MeetingKurz[] }>("/meetings", { schluessel }), frage<Freigabe[]>("/freigaben", { schluessel }),
      frage<{ vorschlaege: TerminVorschlag[] }>("/termine", { schluessel }), frage<{ entwuerfe: number }>("/angebote/mails/zahl", { schluessel }),
      frage<{ aufgabe: ChromeStand | null }>("/erweiterung", { schluessel }).catch(() => ({ aufgabe: null })),
    ]).then(([aufgaben, wissen, post, meetings, freigaben, termine, mails, chrome]) =>
      setStand({ aufgaben, wissen, post, meetings: meetings.meetings, freigaben, termine: termine.vorschlaege, mails: mails.entwuerfe, chrome: chrome.aufgabe }), () => undefined);
  }, [schluessel]);
  useEffect(lade, [lade, takt]);
  // Nur in kurzem Takt, solange sichtbar etwas läuft (eine Aufgabe im Chrome, ein Entwurf wird geschrieben). Sonst selten:
  // Bewegt sich etwas bei den Agenten, meldet das Gespräch es über takt (Analyse vom 03.12.2026, weniger Last für den Server).
  const inBewegung = Boolean(stand && (["laeuft", "fragt"].includes(stand.chrome?.stand ?? "") || (stand.post.entwuerfe ?? []).some((e) => e.status === "wird_geschrieben")));
  useEffect(() => {
    const uhr = window.setInterval(lade, inBewegung ? 5000 : 25000);
    return () => window.clearInterval(uhr);
  }, [lade, inBewegung]);
  const neu = () => { lade(); geaendert(); };

  const entwuerfe = stand?.post.entwuerfe ?? [];
  const karten: Karte[] = [];
  const tipp = (id: string, art: string, text: string, knopf: string, tu: () => void) =>
    karten.push({ id, art, inhalt: <div className="tippkarte"><p>{text}</p><button className="haupt" type="button" onClick={tu}>{knopf}</button></div> });
  const chrome = stand?.chrome && ["laeuft", "fragt"].includes(stand.chrome.stand) ? stand.chrome : null;
  if (chrome?.rueckfrage) {
    // Der Browser-Agent wartet auf die Person: Das liegt ganz oben, damit keine Aufgabe unbemerkt hängt.
    karten.push({ id: `chrome-${chrome.rueckfrage.id}`, art: "Der Browser-Agent fragt", inhalt: <ChromeAufgabe aufgabe={chrome} schluessel={schluessel} danach={neu} /> });
  }
  if (stand) {
    entwuerfe.filter((e) => e.status !== "wird_geschrieben").forEach((e) => karten.push({ id: `mail-${e.id}`, art: "Mail",
      inhalt: <MailEntwurf key={e.id + e.status + e.text + (e.postfach_id ?? "")} schluessel={schluessel} entwurf={e} postfaecher={stand.post.postfaecher} geaendert={neu} /> }));
    stand.termine.filter((v) => v.status === "wartet").forEach((v) => karten.push({ id: `termin-${v.id}`, art: "Termin", inhalt: <TerminVorschlaege schluessel={schluessel} nur={v.id} /> }));
    stand.freigaben.filter((f) => f.werkzeug !== "mail_senden" && f.werkzeug !== "termin_eintragen")
      .forEach((f) => karten.push({ id: `frei-${f.id}`, art: "Freigabe", inhalt: <Freigaben schluessel={schluessel} art="offene" nur={f.id} geaendert={neu} /> }));
    if (stand.mails > 0) karten.push({ id: "angebote", art: "Händler-Angebote", inhalt: <AngeboteJa zahl={stand.mails} oeffne={zuAngeboten} /> });
    stand.meetings.filter((m) => m.status === "bereit").forEach((m) => tipp(`meeting-${m.id}`, "Meeting", `${m.titel || "Meeting"}: Das Ergebnis ist sortiert. Prüf es und gib es frei.`, "Ergebnis ansehen", () => zumMeeting(m.id)));
    stand.meetings.filter((m) => m.status === "laeuft" || m.status === "fehler" || (m.status === "wird_sortiert" && !m.schritt))
      .forEach((m) => tipp(`haengt-${m.id}`, "Meeting", `${m.titel || "Meeting"} wurde nicht beendet. Ich kann die gespeicherte Mitschrift sortieren.`, "Öffnen", () => zumMeeting(m.id)));
    stand.aufgaben.aufgaben.filter((a) => a.status === "vorschlag").forEach((a) => tipp(`aufgabe-${a.id}`, a.fuer.ich ? "Vorschlag für eine Aufgabe" : `Aufgabe für ${a.fuer.name.split(" ")[0]}`, a.titel, "In Aufgaben ansehen", zuAufgaben));
    (stand.wissen.darf_entscheiden ? stand.wissen.vorschlaege : []).forEach((v) => tipp(`regel-${v.id}`, "Vorschlag für die Firma", v.text, "Im Gedächtnis ansehen", zumGedaechtnis));
  }
  const zahl = karten.length;
  useEffect(() => { if (stand) lage(tageslage(stand, zahl)); }, [stand, zahl, lage]);

  const klasse = kopf ? "seite mitleiste platzspalte handy" : "seite platzspalte";
  if (!stand) return <main className={klasse}>{kopf}</main>;
  const schreibt = entwuerfe.filter((e) => e.status === "wird_geschrieben");
  const gaenge = arbeitsgaenge(stand.meetings, stand.wissen.lernt, Boolean(stand.aufgaben.sortiert), entwuerfe);
  const leer: ReactNode = <><span className="haken-gross" aria-hidden="true">✓</span><strong>Alles erledigt</strong><span className="leise">Nichts wartet auf dein Ja.</span></>;
  return (
    <main className={klasse}>
      {kopf}
      {schreibt.map((e) => <p className="schreibtgerade" key={e.id} role="status"><span className="punkt an" />Der Schreib-Agent schreibt an {e.an_name || e.an[0] || "den Empfänger"} …</p>)}
      <Stapel karten={karten} leer={leer} />
      {chrome && !chrome.rueckfrage && <section className="karte"><ChromeAufgabe aufgabe={chrome} schluessel={schluessel} danach={neu} /></section>}
      <Belege schluessel={schluessel} takt={stand} />
      <Arbeit gaenge={gaenge} />
      <HaendlerKarte schluessel={schluessel} oeffne={zuAngeboten} />
      <Aufgefallen schluessel={schluessel} besprechen={sprechen} />
      <PortalAntworten schluessel={schluessel} />
    </main>
  );
}
