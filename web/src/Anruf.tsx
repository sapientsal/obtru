import { useCallback, useEffect, useState } from "react";

import { ERGEBNIS } from "./Anrufe";
import { Figur } from "./Figur";
import { dauerText } from "./Mithoeren";
import { frage } from "./server";

type Einwand = { einwand: string; zitat: string; reaktion: string; bewertung: "gut" | "ausbaufaehig" | "uebergangen"; besser: string };
export type Auswertung = {
  verkaeufer: string; kunde: string; zusammenfassung: string; ergebnis: string; ergebnis_text: string; gesamt: number; naechstes_mal: string;
  kundenart: { typ: string; rolle: string; interesse: string; begruendung: string; umgang: string };
  stimmung: { anfang: string; ende: string; text: string };
  bedarf: string[]; vorbereitung: string[];
  folgeschritte?: { art: "termin" | "mail" | "aufgabe"; text: string; wann: string; an_name: string; angelegt: string; hinweis: string }[];
  phasen: { phase: string; note: number; begruendung: string }[];
  einwaende: Einwand[];
  kaufsignale: { zitat: string; bedeutung: string; genutzt: boolean }[];
  staerken: { punkt: string; zitat: string }[];
  verbesserungen: { punkt: string; zitat: string; besser: string }[];
  fehler?: string;
};
export type Kennzahlen = { dauer_sekunden?: number; redeanteil?: number; fragen?: number; laengster_monolog_woerter?: number; fragen_des_kunden?: number; woerter?: number };
type Eintrag = {
  id: string; titel: string; status: string; dauer_sekunden: number; erstellt_am: string; punkte: number;
  mitschrift: { wer: string; text: string }[]; stand: "wartet" | "laeuft" | "fertig" | "fehler" | "zu_kurz"; auswertung: Auswertung | Record<string, never>; kennzahlen: Kennzahlen;
};
type Eigenschaften = { schluessel: string; id: string; zurueck: () => void; zumMeeting: (id: string) => void };

const TYP: Record<string, string> = { macher: "Macher", analytiker: "Analytiker", beziehung: "Beziehungsmensch", skeptiker: "Skeptiker", preisfokus: "Preis im Blick", unklar: "noch unklar" };
const ROLLE: Record<string, string> = { entscheider: "entscheidet selbst", mitentscheider: "entscheidet mit", anwender: "Anwender", vorzimmer: "leitet weiter", unklar: "Rolle unklar" };
const INTERESSE: Record<string, string> = { hoch: "Interesse hoch", mittel: "Interesse mittel", gering: "Interesse gering", unklar: "Interesse unklar" };
const PHASE: Record<string, string> = { einstieg: "Einstieg", bedarf: "Bedarf erfragen", nutzen: "Nutzen zeigen", einwaende: "Einwände", abschluss: "Nächster Schritt" };
const URTEIL: Record<Einwand["bewertung"], string> = { gut: "gut gelöst", ausbaufaehig: "geht besser", uebergangen: "übergangen" };

const FOLGE: Record<string, string> = { termin: "Termin", mail: "Mail", aufgabe: "Aufgabe" };

/** „2026-12-07T15:00“ wird zu „Mo., 7.12., 15:00 Uhr“, ein reines Datum zu „Mo., 7.12.“. */
export function wannText(wann: string): string {
  const [tag, zeit] = wann.split("T");
  const [jahr, monat, nr] = tag.split("-").map(Number);
  if (!jahr || !monat || !nr) return wann;
  const kurz = ["So.", "Mo.", "Di.", "Mi.", "Do.", "Fr.", "Sa."][new Date(jahr, monat - 1, nr).getDay()];
  return `${kurz}, ${nr}.${monat}.${zeit ? `, ${zeit.slice(0, 5)} Uhr` : ""}`;
}

/** Der Redeanteil in Worten: Wer verkauft, sollte eher zuhören als reden. */
export function redeUrteil(anteil: number | undefined): string {
  if (anteil === undefined) return "";
  if (anteil > 65) return "Du hast deutlich mehr geredet als dein Gegenüber.";
  if (anteil > 55) return "Du hast etwas mehr geredet als dein Gegenüber.";
  if (anteil < 30) return "Dein Gegenüber hat fast alles erzählt.";
  return "Ausgewogen: Dein Gegenüber kam gut zu Wort.";
}

const Zitat = ({ text }: { text: string }) => (text ? <blockquote className="zitat">„{text}“</blockquote> : null);

/** Ein Anruf mit seiner Auswertung: Coaching für die Person, die telefoniert hat. */
export function Anruf({ schluessel, id, zurueck, zumMeeting }: Eigenschaften) {
  const [anruf, setAnruf] = useState<Eintrag | null>(null);
  const [meldung, setMeldung] = useState("");
  const [wortlaut, setWortlaut] = useState(false);
  const lade = useCallback(() => frage<Eintrag>(`/anrufe/${id}`, { schluessel }).then(setAnruf, (grund) => setMeldung(grund instanceof Error ? grund.message : "Fehler")), [id, schluessel]);
  const arbeitet = !anruf || anruf.stand === "wartet" || anruf.stand === "laeuft";
  useEffect(() => {
    void lade();
    if (!arbeitet) return;
    const takt = window.setInterval(lade, 3000);
    return () => window.clearInterval(takt);
  }, [lade, arbeitet]);

  async function nochmal() {
    setMeldung("");
    try {
      await frage(`/anrufe/${id}/nochmal`, { methode: "POST", schluessel });
      await lade();
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
  }

  const a = anruf?.stand === "fertig" ? (anruf.auswertung as Auswertung) : null;
  const z = anruf?.kennzahlen ?? {};
  const ich = a?.verkaeufer ?? "";
  return (
    <main className="seite mitleiste anruf">
      <div className="kopfzeile"><span className="etikett">ANRUF · NUR FÜR DICH</span><button className="schlicht" type="button" onClick={zurueck}>Zurück</button></div>
      <h1 className="links">{a?.kunde || anruf?.titel || "Anruf"}</h1>
      {meldung && <p className="fehler" role="alert">{meldung}</p>}
      {anruf && arbeitet && (
        <div className="karte mittig"><Figur groesse={56} zustand="denkt" /><p>Ich werte den Anruf aus. Das dauert etwa eine Minute.</p>
          <p className="leise">Erst trenne ich die Stimmen, dann lese ich das Gespräch als Ganzes.</p></div>
      )}
      {anruf?.stand === "zu_kurz" && <p className="karte leise">Das Gespräch war zu kurz für eine Auswertung.</p>}
      {anruf?.stand === "fehler" && (
        <div className="karte"><p>{(anruf.auswertung as Auswertung).fehler ?? "Die Auswertung ist gescheitert."}</p>
          <button className="haupt klein" type="button" onClick={() => void nochmal()}>Noch einmal auswerten</button></div>
      )}
      {a && anruf && (
        <section className="spalte auswertung">
          <div className="karte gesamt">
            <div className="note"><b>{a.gesamt}</b><span>von 10</span></div>
            <div><strong>{ERGEBNIS[a.ergebnis] ?? a.ergebnis}</strong><p>{a.ergebnis_text}</p><p className="leise">{dauerText(anruf.dauer_sekunden)} Minuten</p></div>
          </div>
          {a.naechstes_mal && <div className="karte merksatz"><span className="etikett gold">BEIM NÄCHSTEN ANRUF</span><p>{a.naechstes_mal}</p></div>}
          {(a.folgeschritte ?? []).length > 0 && <div className="karte"><span className="etikett">WAS JETZT ZU TUN IST</span>
            <ul className="folgen">{(a.folgeschritte ?? []).map((f) => <li key={f.art + f.text}>
              <b>{FOLGE[f.art]}{f.wann ? `, ${wannText(f.wann)}` : ""}</b><span>{f.text}</span>
              {f.angelegt && <em className="gut">{f.angelegt === "termin" ? "Liegt als Termin-Vorschlag unter Heute. Eingetragen wird nach deinem Ja." : "Der Entwurf liegt unter Heute. Gesendet wird nach deinem Ja."}</em>}
              {f.hinweis && <em>{f.hinweis}</em>}
              {f.art === "aufgabe" && <em>Kommt mit den Punkten des Gesprächs in deine Aufgaben, sobald du sie freigibst.</em>}</li>)}</ul></div>}
          <div className="karte"><span className="etikett">WORUM ES GING</span><p>{a.zusammenfassung}</p>
            {a.bedarf.length > 0 && <><span className="etikett">WAS DER KUNDE BRAUCHT</span><ul className="punkte">{a.bedarf.map((b) => <li key={b}>{b}</li>)}</ul></>}</div>

          <div className="karte"><span className="etikett">WAS FÜR EIN KUNDE</span>
            <div className="marken"><span className="marke stark">{TYP[a.kundenart.typ] ?? a.kundenart.typ}</span><span className="marke">{ROLLE[a.kundenart.rolle] ?? a.kundenart.rolle}</span><span className="marke">{INTERESSE[a.kundenart.interesse] ?? a.kundenart.interesse}</span></div>
            <p>{a.kundenart.begruendung}</p><p><strong>So sprichst du mit ihm:</strong> {a.kundenart.umgang}</p>
            {a.stimmung.text && <p className="leise">Stimmung: {a.stimmung.anfang} → {a.stimmung.ende}. {a.stimmung.text}</p>}</div>

          {z.redeanteil !== undefined && (
            <div className="karte"><span className="etikett">GEZÄHLT</span>
              <div className="zahlen"><div><b>{z.redeanteil} %</b><span>dein Redeanteil</span></div><div><b>{z.fragen}</b><span>deine Fragen</span></div>
                <div><b>{z.laengster_monolog_woerter}</b><span>Wörter am Stück</span></div><div><b>{z.fragen_des_kunden}</b><span>Fragen des Kunden</span></div></div>
              <div className="balken" aria-hidden="true"><span style={{ width: `${z.redeanteil}%` }} /></div>
              <p className="leise">{redeUrteil(z.redeanteil)}</p></div>
          )}

          <div className="karte"><span className="etikett">DAS GESPRÄCH IN FÜNF SCHRITTEN</span>
            {a.phasen.map((p) => (
              <div className="phase" key={p.phase}>
                <div className="phasenkopf"><strong>{PHASE[p.phase] ?? p.phase}</strong>
                  <span className="noten" aria-label={p.note ? `${p.note} von 5` : "kam nicht vor"}>{[1, 2, 3, 4, 5].map((n) => <i key={n} className={n <= p.note ? "voll" : ""} />)}</span></div>
                <p className="leise">{p.note ? p.begruendung : p.begruendung || "Kam in diesem Gespräch nicht vor."}</p>
              </div>
            ))}</div>

          {a.verbesserungen.length > 0 && (
            <div className="karte"><span className="etikett gold">WAS BESSER GEHT</span>
              {a.verbesserungen.map((v) => <div className="lehre" key={v.punkt}><p><strong>{v.punkt}</strong></p><Zitat text={v.zitat} /><p className="besser"><span>Besser:</span> {v.besser}</p></div>)}</div>
          )}
          {a.staerken.length > 0 && (
            <div className="karte"><span className="etikett gruen">WAS GUT WAR</span>
              {a.staerken.map((s) => <div className="lehre" key={s.punkt}><p><strong>{s.punkt}</strong></p><Zitat text={s.zitat} /></div>)}</div>
          )}
          {a.einwaende.length > 0 && (
            <div className="karte"><span className="etikett">EINWÄNDE DES KUNDEN</span>
              {a.einwaende.map((e) => (
                <div className="lehre" key={e.einwand}><p><strong>{e.einwand}</strong> <span className={`marke ${e.bewertung}`}>{URTEIL[e.bewertung]}</span></p><Zitat text={e.zitat} />
                  <p className="leise">Deine Reaktion: {e.reaktion}</p>{e.besser && <p className="besser"><span>Besser:</span> {e.besser}</p>}</div>
              ))}</div>
          )}
          {a.kaufsignale.length > 0 && (
            <div className="karte"><span className="etikett">KAUFSIGNALE</span>
              {a.kaufsignale.map((k) => <div className="lehre" key={k.zitat}><Zitat text={k.zitat} /><p>{k.bedeutung} <span className={`marke ${k.genutzt ? "gut" : "uebergangen"}`}>{k.genutzt ? "aufgegriffen" : "nicht aufgegriffen"}</span></p></div>)}</div>
          )}
          {a.vorbereitung.length > 0 && <div className="karte"><span className="etikett">FÜRS NÄCHSTE GESPRÄCH MIT DIESEM KUNDEN</span><ul className="punkte">{a.vorbereitung.map((v) => <li key={v}>{v}</li>)}</ul></div>}

          <button className="haupt breit" type="button" onClick={() => zumMeeting(anruf.id)}>
            {anruf.status === "bereit" ? `Was daraus folgt: ${anruf.punkte} ${anruf.punkte === 1 ? "Punkt" : "Punkte"} prüfen und freigeben` : "Folgeschritte ansehen"}</button>
          <button className="schlicht mittig" type="button" onClick={() => setWortlaut(!wortlaut)}>{wortlaut ? "Mitschrift ausblenden" : "Mitschrift ansehen"}</button>
          {wortlaut && <div className="karte wortlaut">{anruf.mitschrift.map((zeile, nr) => <p key={nr}><strong>{zeile.wer === ich ? "Du" : ich ? "Kunde" : zeile.wer}:</strong> {zeile.text}</p>)}</div>}
          <button className="schlicht mittig" type="button" onClick={() => void nochmal()}>Noch einmal auswerten</button>
        </section>
      )}
    </main>
  );
}
