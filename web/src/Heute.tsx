import { useCallback, useEffect, useState } from "react";

import { AgentenZeile } from "./Agenten";
import { BriefingKarte } from "./Briefing";
import { useBreit } from "./Rahmen";
import { AgentenKarte, AngeboteJa, HaendlerKarte, Kacheln, kurzlage } from "./Uebersicht";
import { Zentrale } from "./Zentrale";
import { fristText } from "./Aufgabe";
import { Arbeit, arbeitsgaenge } from "./Arbeit";
import { Aufgefallen } from "./Aufgefallen";
import type { AufgabenStand } from "./Aufgaben";
import { Freigaben } from "./Freigaben";
import { MeetingKarte, type MeetingKurz } from "./MeetingKarte";
import { MailEntwurf } from "./MailEntwurf";
import { Post, type PostStand } from "./Post";
import { TerminVorschlaege, type TerminVorschlag } from "./Termine";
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
  zuAngeboten: () => void; zuAgenten: () => void; gehe: (ziel: string) => void;
};

/** Heute: was auf ein Ja wartet und was fällig ist. */
export function Heute({ schluessel, abgemeldet, zuAufgaben, zumGedaechtnis, sprechen, nacherzaehlen, zumMeeting, mithoeren, wartet, geaendert,
  zuAngeboten, zuAgenten, gehe }: Eigenschaften) {
  const [ich, setIch] = useState<Ich | null>(null);
  const [aufgaben, setAufgaben] = useState<AufgabenStand | null>(null);
  const [wissen, setWissen] = useState<Wissen | null>(null);
  const [meetings, setMeetings] = useState<MeetingKurz[]>([]);
  const [quellen, setQuellen] = useState<string[]>([]);
  const [post, setPost] = useState<PostStand | null>(null);
  const [mails, setMails] = useState({ entwuerfe: 0, antworten: 0 });
  const [termineAlsDatei, setTermineAlsDatei] = useState(0);       // ohne Kalender: warten ohne Freigabe, zählen also hier
  const breit = useBreit();

  const lade = useCallback(() => {
    frage<AufgabenStand>("/aufgaben", { schluessel }).then(setAufgaben, () => undefined);
    frage<Wissen>("/gedaechtnis", { schluessel }).then(setWissen, () => undefined);
    frage<PostStand>("/post", { schluessel }).then(setPost, () => undefined);
    frage<{ entwuerfe: number; antworten: number }>("/angebote/mails/zahl", { schluessel }).then(setMails, () => undefined);
    frage<{ vorschlaege: TerminVorschlag[] }>("/termine", { schluessel })
      .then((t) => setTermineAlsDatei(t.vorschlaege.filter((v) => v.status === "wartet" && v.kalender === "datei").length), () => undefined);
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

  if (!ich || !aufgaben || !wissen) return <main className="seite mitleiste weit" />;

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
  const jaZahl = wartet + mails.entwuerfe + termineAlsDatei;
  const termineHeute = (post?.termine ?? []).filter((x) => x.beginn.slice(0, 10) <= heute && x.ende.slice(0, 10) >= heute).length;
  const briefing = <BriefingKarte schluessel={schluessel} vorlesen={sprechen} gehe={gehe}
    ersatz={kurzlage({ wartet: jaZahl, faellig: faellig.length, antworten: mails.antworten, termine: termineHeute })} />;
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
    <main className="seite mitleiste weit heute">
      <div className="kopfzeile">
        <span className="etikett">{wochentag(heute)} · {Number(tag)}.{Number(monat)}.</span>
        <span className="etikett">{ich.firma.name}</span>
      </div>
      <h1 className="links">{tagesgruss(new Date().getHours())}, {ich.konto.name.split(" ")[0]}</h1>
      {breit && <Zentrale fragen={SCHNELLFRAGEN} sprechen={sprechen}
        lage={{ ja: jaZahl, mails: post?.mails_warten_auf_antwort?.length ?? 0, termine: termineHeute, faellig: faellig.length }}
        oeffne={(id) => (id === "aufgaben" ? zuAufgaben() : document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" }))} />}
      {!breit && briefing}
      {!breit && <AgentenZeile schluessel={schluessel} zuAgenten={zuAgenten} />}
      <Kacheln schluessel={schluessel} oeffne={zuAngeboten} />

      <div className="heuteraster">
      <div className="heutespalte">
      {jaZahl > 0 && (
        <section className="spalte eng jabereich" id="ja">
          <h2 className="etikett">Braucht dein Ja · {jaZahl}</h2>
          <TerminVorschlaege schluessel={schluessel} />
          <AngeboteJa zahl={mails.entwuerfe} oeffne={zuAngeboten} />
          {entwuerfe.filter((e) => e.status !== "wird_geschrieben").map((e) => (
            <MailEntwurf key={e.id + e.status + e.text + (e.postfach_id ?? "")} schluessel={schluessel} entwurf={e} postfaecher={post?.postfaecher}
              geaendert={() => { lade(); geaendert(); }} />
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
        const meldung = await frage("/post/entwuerfe", { methode: "POST", daten: { mail_id: mailId, art, anlass }, schluessel })
          .then(() => "", (grund: Error) => grund.message || "Der Entwurf ließ sich nicht starten.");
        lade();
        geaendert();
        return meldung;
      }} imBlick={async (mailId) => {
        await frage("/post/vorgaenge", { methode: "POST", daten: { mail_id: mailId }, schluessel }).catch(() => undefined);
        lade();
      }} />
      <Vorgaenge schluessel={schluessel} vorgaenge={post?.vorgaenge ?? []} geaendert={lade} />

      {faellig.length > 0 && (
        <section className="spalte eng">
          <h2 className="etikett">Heute fällig · {faellig.length}</h2>
          <button className="karte liste tipp" type="button" onClick={zuAufgaben}>{faellig.map(zeile)}</button>
        </section>
      )}

      {naechste.length > 0 && (
        <section className="spalte eng">
          <h2 className="etikett">Als nächstes</h2>
          <button className="karte liste tipp" type="button" onClick={zuAufgaben}>{naechste.map(zeile)}</button>
        </section>
      )}

      {!breit && <section className="spalte eng">
        <h2 className="etikett">Frag mich</h2>
        <div className="schnellfragen">
          {SCHNELLFRAGEN.map((text) => <button key={text} type="button" onClick={() => sprechen(text)}>{text}</button>)}
        </div>
      </section>}

      {!breit && meine.length === 0 && vorschlaege.length === 0 && (
        <button className="sprechkarte" type="button" onClick={() => sprechen()}>
          <span className="mikro" aria-hidden="true">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <rect x="9" y="3" width="6" height="11" rx="3" /><path d="M5 11a7 7 0 0 0 14 0" /><path d="M12 18v3" />
            </svg>
          </span>
          <span><strong>Mit Obtru sprechen</strong><span className="leise">Erzähl, was heute ansteht</span></span>
        </button>
      )}

      <MeetingKarte schluessel={schluessel} meetings={meetings} quellen={quellen} nacherzaehlen={() => nacherzaehlen(meetings.map((m) => m.id))} oeffne={zumMeeting} mithoeren={mithoeren} />
      </div>

      <div className="heutespalte">
        {breit && briefing}
        <Arbeit gaenge={gaenge} />
        {breit && <AgentenKarte schluessel={schluessel} zuAgenten={zuAgenten} />}
        <HaendlerKarte schluessel={schluessel} oeffne={zuAngeboten} />
        <Aufgefallen schluessel={schluessel} besprechen={sprechen} />
        <PortalAntworten schluessel={schluessel} />
      </div>
      </div>

      {gelernt > 0 && (
        <button className="heutefuss" type="button" onClick={zumGedaechtnis}>
          <span>{gelernt === 1 ? "1 neuer Eintrag" : `${gelernt} neue Einträge`} im Gedächtnis diese Woche</span><span className="gold">Ansehen ›</span>
        </button>
      )}
    </main>
  );
}
