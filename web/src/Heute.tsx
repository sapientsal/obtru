import { useCallback, useEffect, useState } from "react";

import { AgentenZeile } from "./Agenten";
import { fristText } from "./Aufgabe";
import { Arbeit, arbeitsgaenge } from "./Arbeit";
import { Aufgefallen } from "./Aufgefallen";
import type { AufgabenStand } from "./Aufgaben";
import { Freigaben } from "./Freigaben";
import { MeetingKarte, type MeetingKurz } from "./MeetingKarte";
import { MailEntwurf } from "./MailEntwurf";
import { Post, type PostStand } from "./Post";
import { PortalAntworten } from "./PortalAntworten";
import { Vorgaenge } from "./Vorgaenge";
import { frage, type Ich } from "./server";
import { tagesgruss, tageBis, wochentag } from "./texte";

type Wissen = {
  ich: { erstellt_am: string }[]; firma: { erstellt_am: string }[];
  vorschlaege: { id: string; text: string; von: string | null }[]; darf_entscheiden: boolean; lernt: boolean;
};
/** Nur Fragen, die Obtru aus Aufgaben, Gedächtnis und Meetings wirklich beantworten kann. */
const SCHNELLFRAGEN = ["Was steht bei mir an?", "Wartet etwas auf mich?", "Was fällt dir auf?"];

type Eigenschaften = {
  schluessel: string; abgemeldet: (grund?: string) => void;
  zuAufgaben: () => void; zumGedaechtnis: () => void; sprechen: (frage?: string) => void; wartet: number; geaendert: () => void;
  nacherzaehlen: (bekannt: string[]) => void; zumMeeting: (id: string) => void; mithoeren: (quelle: "vor_ort" | "rechner") => void;
  zuAngeboten: () => void; zuAgenten: () => void;
};

/** Heute: was auf ein Ja wartet und was fällig ist. */
export function Heute({ schluessel, abgemeldet, zuAufgaben, zumGedaechtnis, sprechen, nacherzaehlen, zumMeeting, mithoeren, wartet, geaendert,
  zuAngeboten, zuAgenten }: Eigenschaften) {
  const [ich, setIch] = useState<Ich | null>(null);
  const [aufgaben, setAufgaben] = useState<AufgabenStand | null>(null);
  const [wissen, setWissen] = useState<Wissen | null>(null);
  const [meetings, setMeetings] = useState<MeetingKurz[]>([]);
  const [quellen, setQuellen] = useState<string[]>([]);
  const [post, setPost] = useState<PostStand | null>(null);

  const lade = useCallback(() => {
    frage<AufgabenStand>("/aufgaben", { schluessel }).then(setAufgaben, () => undefined);
    frage<Wissen>("/gedaechtnis", { schluessel }).then(setWissen, () => undefined);
    frage<PostStand>("/post", { schluessel }).then(setPost, () => undefined);
    frage<{ meetings: MeetingKurz[]; quellen: string[] }>("/meetings", { schluessel }).then((antwort) => {
      setMeetings(antwort.meetings);
      setQuellen(antwort.quellen);
    }, () => undefined);
  }, [schluessel]);

  useEffect(() => {
    frage<Ich>("/ich", { schluessel }).then(setIch, (grund: Error) => abgemeldet(grund.message));
    lade();
  }, [schluessel, abgemeldet, lade]);

  const entwuerfe = post?.entwuerfe ?? [];
  const gaenge = arbeitsgaenge(meetings, Boolean(wissen?.lernt), Boolean(aufgaben?.sortiert), entwuerfe);
  const arbeitet = gaenge.length > 0;
  useEffect(() => {
    if (!arbeitet) return;
    const takt = window.setInterval(lade, 2500);
    return () => window.clearInterval(takt);
  }, [arbeitet, lade]);

  if (!ich || !aufgaben || !wissen) return <main className="seite mitleiste" />;

  const heute = aufgaben.heute;
  const meine = aufgaben.aufgaben.filter((a) => a.status === "offen" && a.fuer.ich);
  const faellig = meine.filter((a) => a.faellig_am && tageBis(a.faellig_am, heute) <= 0);
  const naechste = meine.filter((a) => !faellig.includes(a)).slice(0, 3);
  const vorschlaege = aufgaben.aufgaben.filter((a) => a.status === "vorschlag");
  const regeln = wissen.darf_entscheiden ? wissen.vorschlaege : [];
  const bereit = meetings.filter((m) => m.status === "bereit");
  const haengt = meetings.filter((m) => m.status === "laeuft" || m.status === "fehler" || (m.status === "wird_sortiert" && !m.schritt));
  const woche = Date.now() - 7 * 24 * 3600 * 1000;
  const gelernt = [...wissen.ich, ...wissen.firma].filter((e) => new Date(e.erstellt_am).getTime() > woche).length;
  const [, monat, tag] = heute.split("-");
  const zeile = (a: (typeof meine)[number]) => {
    const wann = fristText(a, heute);
    return (
      <span className="zeile" key={a.id}>
        <span>{a.titel}</span>
        {wann && <span className={`leise knapp ${wann.dringend ? "dringend" : ""}`}>{a.art === "zusage" ? "Zusage · " : ""}{wann.text}</span>}
      </span>
    );
  };

  return (
    <main className="seite mitleiste">
      <div className="kopfzeile">
        <span className="etikett">{wochentag(heute).toUpperCase()} · {Number(tag)}.{Number(monat)}.</span>
        <span className="etikett">{ich.firma.name.toUpperCase()}</span>
      </div>
      <h1 className="links">{tagesgruss(new Date().getHours())}, {ich.konto.name.split(" ")[0]}</h1>
      <AgentenZeile schluessel={schluessel} zuAgenten={zuAgenten} zuAngeboten={zuAngeboten} />

      <Arbeit gaenge={gaenge} />
      <Aufgefallen schluessel={schluessel} besprechen={sprechen} />
      <PortalAntworten schluessel={schluessel} />

      {wartet > 0 && (
        <section className="spalte eng">
          <h2 className="etikett">BRAUCHT DEIN JA · {wartet}</h2>
          {entwuerfe.filter((e) => e.status !== "wird_geschrieben").map((e) => (
            <MailEntwurf key={e.id + e.status + e.text} schluessel={schluessel} entwurf={e} geaendert={() => { lade(); geaendert(); }} />
          ))}
          <Freigaben schluessel={schluessel} art="offene" geaendert={geaendert} />
          {haengt.map((m) => (
            <button className="karte tipp warm" type="button" key={m.id} onClick={() => zumMeeting(m.id)}>
              <span className="tippkopf"><span className="dringend">MEETING · {m.status === "laeuft" ? "NICHT BEENDET" : "UNTERBROCHEN"}</span></span>
              <span>{m.titel || "Meeting"}: mit der gespeicherten Mitschrift sortieren</span>
            </button>
          ))}
          {bereit.map((m) => (
            <button className="karte tipp warm" type="button" key={m.id} onClick={() => zumMeeting(m.id)}>
              <span className="tippkopf"><span className="gold">AUS DEM MEETING</span><span>{m.punkte === 1 ? "1 PUNKT" : `${m.punkte} PUNKTE`}</span></span>
              <span>{m.titel || "Meeting"}: Ergebnis prüfen und freigeben</span>
            </button>
          ))}
          {vorschlaege.slice(0, 3).map((a) => (
            <button className="karte tipp warm" type="button" key={a.id} onClick={zuAufgaben}>
              <span className="tippkopf"><span className="gold">VORSCHLAG FÜR EINE AUFGABE</span><span>{a.fuer.ich ? "" : `FÜR ${a.fuer.name.split(" ")[0].toUpperCase()}`}</span></span>
              <span>{a.titel}</span>
            </button>
          ))}
          {vorschlaege.length > 3 && <button className="schlicht" type="button" onClick={zuAufgaben}>UND {vorschlaege.length - 3} WEITERE</button>}
          {regeln.slice(0, 3).map((v) => (
            <button className="karte tipp" type="button" key={v.id} onClick={zumGedaechtnis}>
              <span className="tippkopf"><span>VORSCHLAG FÜR DIE FIRMA</span><span>{v.von ? `VON ${v.von.split(" ")[0].toUpperCase()}` : ""}</span></span>
              <span>{v.text}</span>
            </button>
          ))}
        </section>
      )}

      <Post stand={post} entwirf={async (mailId, art, anlass) => {
        await frage("/post/entwuerfe", { methode: "POST", daten: { mail_id: mailId, art, anlass }, schluessel }).catch(() => undefined);
        lade();
        geaendert();
      }} imBlick={async (mailId) => {
        await frage("/post/vorgaenge", { methode: "POST", daten: { mail_id: mailId }, schluessel }).catch(() => undefined);
        lade();
      }} />
      <Vorgaenge schluessel={schluessel} vorgaenge={post?.vorgaenge ?? []} geaendert={lade} />

      <section className="spalte eng">
        <h2 className="etikett">HEUTE FÄLLIG · {faellig.length}</h2>
        {faellig.length > 0
          ? <button className="karte liste tipp" type="button" onClick={zuAufgaben}>{faellig.map(zeile)}</button>
          : <p className="leer">{meine.length > 0 ? "Heute ist nichts fällig." : "Noch keine Aufgaben. Sag mir im Gespräch, was ansteht, dann halte ich es fest."}</p>}
      </section>

      {naechste.length > 0 && (
        <section className="spalte eng">
          <h2 className="etikett">ALS NÄCHSTES</h2>
          <button className="karte liste tipp" type="button" onClick={zuAufgaben}>{naechste.map(zeile)}</button>
        </section>
      )}

      <section className="spalte eng">
        <h2 className="etikett">FRAG MICH</h2>
        <div className="schnellfragen">
          {SCHNELLFRAGEN.map((text) => <button key={text} type="button" onClick={() => sprechen(text)}>{text}</button>)}
        </div>
      </section>

      {meine.length === 0 && vorschlaege.length === 0 && (
        <button className="sprechkarte" type="button" onClick={() => sprechen()}>
          <span className="mikro" aria-hidden="true">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#1A1300" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <rect x="9" y="3" width="6" height="11" rx="3" /><path d="M5 11a7 7 0 0 0 14 0" /><path d="M12 18v3" />
            </svg>
          </span>
          <span><strong>Mit Obtru sprechen</strong><span className="leise">Erzähl, was heute ansteht</span></span>
        </button>
      )}

      <MeetingKarte schluessel={schluessel} meetings={meetings} quellen={quellen} nacherzaehlen={() => nacherzaehlen(meetings.map((m) => m.id))} oeffne={zumMeeting} mithoeren={mithoeren} />

      {gelernt > 0 && (
        <button className="heutefuss" type="button" onClick={zumGedaechtnis}>
          <span>{gelernt === 1 ? "1 NEUER EINTRAG" : `${gelernt} NEUE EINTRÄGE`} IM GEDÄCHTNIS DIESE WOCHE</span><span className="gold">ANSEHEN ›</span>
        </button>
      )}
    </main>
  );
}
