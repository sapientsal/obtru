import { useCallback, useEffect, useRef, useState } from "react";

import { AngebotMails } from "./AngebotMails";
import { HaendlerAntworten } from "./Antworten";
import { HaendlerEinstellungen, HaendlerListe } from "./Haendler";
import { Marktpreis } from "./Marktpreis";
import { frage, holeAnsicht, sendeRoh } from "./server";
import { vorKurzem } from "./texte";

type Zusammenfassung = {
  stueck?: number; zeilen?: number; kw?: number | null; marken?: Record<string, number>; modelle?: Record<string, number>;
  kraftstoff?: Record<string, number>; getriebe?: Record<string, number>; laender?: Record<string, number>;
  preis_von?: number | null; preis_bis?: number | null; km_von?: number | null; km_bis?: number | null; jahr_von?: number | null; jahr_bis?: number | null;
};
type Liste = { id: string; name: string; quelle: string; mail_betreff: string; eingegangen_am: string; zusammenfassung: Zusammenfassung; fehler: string; groesse: number;
  passende: number };
type Passend = { id: string; name: string; emails: string[]; stueck: number; grund: string; status: string };
type Fahrzeug = { marke?: string; modell?: string; stueck: number; km?: number; jahr?: number; preis?: number; kraftstoff?: string; land?: string; farbe?: string };
type Stand = { listen: Liste[]; einstellungen: { listen_von: string; zuletzt_abgerufen_am: string | null }; gmail: boolean };

const euro = (zahl: number) => `${zahl.toLocaleString("de-DE", { maximumFractionDigits: 0 })} €`;
const spanne = (von?: number | null, bis?: number | null, form: (z: number) => string = String) =>
  von == null ? "" : von === bis || bis == null ? form(von) : `${form(von)}–${form(bis)}`;
const namen = (werte?: Record<string, number>) => Object.keys(werte ?? {}).slice(0, 3).join(", ");

/** Eine Zeile Überblick, zum Beispiel „76 Stück · Opel · Benzin · France · 7.500–11.300 € · EZ 2023–2025“. */
export function ueberblick(z: Zusammenfassung): string {
  return [z.stueck ? `${z.stueck} Stück` : "", namen(z.marken), namen(z.kraftstoff), namen(z.laender), z.preis_von != null ? `${spanne(z.preis_von, z.preis_bis, (p) => p.toLocaleString("de-DE"))} €` : "",
    z.jahr_von ? `EZ ${spanne(z.jahr_von, z.jahr_bis)}` : "", z.km_von != null ? `${spanne(z.km_von, z.km_bis, (k) => k.toLocaleString("de-DE"))} km` : ""]
    .filter(Boolean).join(" · ");
}

/** Wie viele Händler zu einer Liste passen, als kurzer Satz. */
export function passendeText(zahl: number): string {
  return zahl === 0 ? "Passt zu keinem Händler (oder die Händler sind noch nicht gelesen)." : zahl === 1 ? "Passt zu 1 Händler." : `Passt zu ${zahl} Händlern.`;
}

type Teil = "mails" | "antworten" | "haendler" | "listen";
const MERKER = "obtru.angebote.teil";

function liesTeil(): Teil {
  try {
    const wert = localStorage.getItem(MERKER);
    return wert === "haendler" || wert === "listen" || wert === "antworten" ? wert : "mails";
  } catch {
    return "mails";
  }
}

/** Händler-Angebote: Mails an Händler, die Händler aus HubSpot, die Listen. Einstellungen hinter dem Zahnrad. */
export function Angebote({ schluessel, zurueck }: { schluessel: string; zurueck: () => void }) {
  const [teil, setTeil] = useState<Teil>(liesTeil);
  const [einstellen, setEinstellen] = useState(false);
  const [zahlen, setZahlen] = useState({ mails: 0, antworten: 0, haendler: 0 });
  const [stand, setStand] = useState<Stand | null>(null);
  const [von, setVon] = useState("");
  const [meldung, setMeldung] = useState("");
  const [fehler, setFehler] = useState(false);
  const [beschaeftigt, setBeschaeftigt] = useState(false);
  const [markt, setMarkt] = useState<string | null>(null);
  const [offen, setOffen] = useState<{ id: string; fahrzeuge: Fahrzeug[] } | null>(null);
  const [passend, setPassend] = useState<{ id: string; haendler: Passend[] } | null>(null);
  const auswahl = useRef<HTMLInputElement>(null);

  const lade = useCallback(() => {
    frage<Stand>("/angebote", { schluessel }).then((neu) => { setStand(neu); setVon((alt) => alt || neu.einstellungen.listen_von); }, () => undefined);
  }, [schluessel]);
  useEffect(lade, [lade]);
  useEffect(() => {
    frage<{ entwuerfe: number; antworten: number }>("/angebote/mails/zahl", { schluessel })
      .then((z) => setZahlen((alt) => ({ ...alt, mails: z.entwuerfe, antworten: z.antworten })), () => undefined);
    frage<{ haendler: unknown[] }>("/angebote/haendler", { schluessel }).then((h) => setZahlen((alt) => ({ ...alt, haendler: h.haendler.length })), () => undefined);
  }, [schluessel, teil]);

  function waehle(neu: Teil) {
    setTeil(neu);
    setEinstellen(false);
    try {
      localStorage.setItem(MERKER, neu);
    } catch {
      /* ohne Speicher beginnt die Seite das nächste Mal bei den Mails */
    }
  }

  async function tue(arbeit: () => Promise<string>) {
    setBeschaeftigt(true);
    setMeldung("");
    try {
      setMeldung(await arbeit());
      setFehler(false);
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
      setFehler(true);
    }
    setBeschaeftigt(false);
    lade();
  }

  async function oeffne(liste: Liste) {
    if (offen?.id === liste.id) return setOffen(null);
    const genau = await frage<{ fahrzeuge: Fahrzeug[] }>(`/angebote/${liste.id}`, { schluessel });
    setOffen({ id: liste.id, fahrzeuge: genau.fahrzeuge });
  }

  async function zeigePassende(liste: Liste) {
    if (passend?.id === liste.id) return setPassend(null);
    setPassend({ id: liste.id, haendler: await frage<Passend[]>(`/angebote/${liste.id}/haendler`, { schluessel }) });
  }

  async function herunterladen(liste: Liste) {
    const adresse = await holeAnsicht(`/angebote/${liste.id}/datei`, schluessel);
    const link = document.createElement("a");
    link.href = adresse;
    link.download = liste.name;
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(adresse), 5000);
  }

  return (
    <main className="seite weit">
      <div className="kopfzeile">
        <span className="etikett">ANGEBOTE</span>
        <button className="schlicht nurhandy" type="button" onClick={zurueck}>ZURÜCK</button>
      </div>
      <div className="seitenkopf">
        <div className="titelblock">
          <h1 className="links">Händler-Angebote</h1>
          <p className="leise">Listen vom Lieferanten, passend an deine Händler. Nichts geht raus ohne dein Ja.</p>
        </div>
        <button className={`zahnrad${einstellen ? " an" : ""}`} type="button" aria-label="Einstellungen" aria-pressed={einstellen}
          onClick={() => setEinstellen(!einstellen)}>⚙</button>
      </div>
      <div className="reiterleiste" role="tablist">
        {([["mails", "Mails", zahlen.mails], ["antworten", "Antworten", zahlen.antworten], ["haendler", "Händler", zahlen.haendler], ["listen", "Listen", stand?.listen.length ?? 0]] as const)
          .map(([id, name, anzahl]) => (
            <button key={id} type="button" role="tab" aria-selected={teil === id && !einstellen} onClick={() => waehle(id)}>
              {name}{anzahl > 0 && <span className={`anzahl${id === "mails" || id === "antworten" ? "" : " grau"}`}>{anzahl}</span>}
            </button>
          ))}
      </div>
      {einstellen && (
        <section className="karte spalte">
          <h2 className="etikett">EINSTELLUNGEN</h2>
          <form className="spalte eng" onSubmit={(e) => {
            e.preventDefault();
            void tue(async () => { await frage("/angebote/einstellungen", { methode: "PUT", daten: { listen_von: von }, schluessel }); return "Gespeichert."; });
          }}>
            <label>Listen kommen per Mail von<input value={von} placeholder="zum Beispiel lieferant.de" onChange={(e) => setVon(e.target.value)} /></label>
            <button type="submit" disabled={beschaeftigt || !von.trim()}>Speichern</button>
          </form>
          {stand && !stand.gmail && <span className="leise">Gmail ist noch nicht verbunden. Das geht unter Mehr → Anbindungen.</span>}
          <HaendlerEinstellungen schluessel={schluessel} />
          {meldung && <span className={fehler ? "fehler" : "leise"} role="status">{meldung}</span>}
        </section>
      )}
      {!einstellen && teil === "mails" && <AngebotMails schluessel={schluessel} />}
      {!einstellen && teil === "antworten" && <HaendlerAntworten schluessel={schluessel} />}
      {!einstellen && teil === "haendler" && <HaendlerListe schluessel={schluessel} zuEinstellungen={() => setEinstellen(true)} />}
      {!einstellen && teil === "listen" && (<>
      <section className="karte spalte">
        <span className="leise">Listen, die per Mail kommen, hole ich jede Stunde aus deinem Gmail. Listen, die nur als Google-Tabelle kommen,
          lädst du als Excel hoch.{stand?.einstellungen.zuletzt_abgerufen_am ? ` Zuletzt nachgeschaut: ${vorKurzem(stand.einstellungen.zuletzt_abgerufen_am)}.` : ""}</span>
        <div className="knopfreihe zwei">
          <button type="button" disabled={beschaeftigt || !stand?.gmail} onClick={() => void tue(async () => {
            const antwort = await frage<{ neu: number; mails: number }>("/angebote/abrufen", { methode: "POST", schluessel });
            return antwort.neu ? `${antwort.neu === 1 ? "1 neue Liste" : `${antwort.neu} neue Listen`} geholt.` : "Keine neuen Listen.";
          })}>{beschaeftigt ? "Schaue nach …" : "Jetzt in Gmail abrufen"}</button>
          <button className="haupt klein" type="button" disabled={beschaeftigt} onClick={() => auswahl.current?.click()}>Liste hochladen</button>
        </div>
        <input ref={auswahl} type="file" hidden accept=".xlsx,.csv" onChange={(e) => {
          const datei = e.target.files?.[0];
          e.target.value = "";
          if (datei) void tue(async () => {
            await sendeRoh(`/angebote?name=${encodeURIComponent(datei.name)}`, datei, datei.type, schluessel);
            return `„${datei.name}“ hochgeladen.`;
          });
        }} />
        {meldung && <span className={fehler ? "fehler" : "leise"} role="status">{meldung}</span>}
      </section>
      <section className="spalte">
        {stand?.listen.length === 0 && <p className="leer">Noch keine Listen.</p>}
        {stand?.listen.map((liste) => (
          <article className="karte spalte" key={liste.id}>
            <span className="zeilenkopf">
              <span><strong>{liste.zusammenfassung.kw ? `KW ${liste.zusammenfassung.kw} · ` : ""}{namen(liste.zusammenfassung.modelle) || liste.name}</strong>
                <span className="leise">{liste.quelle === "gmail" ? "aus Gmail" : "hochgeladen"} · {vorKurzem(liste.eingegangen_am)} · {liste.name}</span></span>
            </span>
            {liste.fehler ? <span className="fehler">{liste.fehler}</span> : <span>{ueberblick(liste.zusammenfassung)}</span>}
            {offen?.id === liste.id && (
              <div className="tabelle">
                <table>
                  <thead><tr><th>Modell</th><th>Stück</th><th>EZ</th><th>km</th><th>Preis</th></tr></thead>
                  <tbody>{offen.fahrzeuge.slice(0, 200).map((f, i) => (
                    <tr key={i}><td>{f.modell}</td><td>{f.stueck}</td><td>{f.jahr ?? ""}</td><td>{f.km?.toLocaleString("de-DE") ?? ""}</td><td>{f.preis ? euro(f.preis) : ""}</td></tr>
                  ))}</tbody>
                </table>
              </div>
            )}
            {!liste.fehler && <span className="leise">{passendeText(liste.passende)}</span>}
            {passend?.id === liste.id && (
              <div className="tabelle">
                <table>
                  <thead><tr><th>Händler</th><th>Warum</th><th>E-Mail</th></tr></thead>
                  <tbody>{passend.haendler.map((h) => (
                    <tr key={h.id}><td>{h.name}</td><td>{h.grund}</td><td>{h.emails[0] ?? "fehlt"}</td></tr>
                  ))}</tbody>
                </table>
              </div>
            )}
            {markt === liste.id && <Marktpreis listeId={liste.id} schluessel={schluessel} />}
            <span className="knopfzeile">
              {!liste.fehler && <button className="schlicht links" type="button" onClick={() => setMarkt(markt === liste.id ? null : liste.id)}>
                {markt === liste.id ? "MARKT ZUKLAPPEN" : "MARKTPREISE"}</button>}
              {liste.passende > 0 && <button className="schlicht links" type="button" onClick={() => void zeigePassende(liste)}>
                {passend?.id === liste.id ? "ZUKLAPPEN" : "PASSENDE HÄNDLER"}</button>}
              {liste.passende === 0 && !liste.fehler && <button className="schlicht links" type="button" onClick={() => void tue(async () => {
                const antwort = await frage<{ passende: number }>(`/angebote/${liste.id}/zuordnen`, { methode: "POST", schluessel });
                return passendeText(antwort.passende);
              })}>ZUORDNEN</button>}
              {!liste.fehler && <button className="schlicht links" type="button" onClick={() => void oeffne(liste)}>{offen?.id === liste.id ? "ZUKLAPPEN" : "FAHRZEUGE ANSEHEN"}</button>}
              <button className="schlicht links" type="button" onClick={() => void herunterladen(liste)}>DATEI</button>
              <button className="schlicht links leise" type="button" onClick={() => void tue(async () => {
                await frage(`/angebote/${liste.id}`, { methode: "DELETE", schluessel });
                return "Gelöscht.";
              })}>LÖSCHEN</button>
            </span>
          </article>
        ))}
      </section>
      </>)}
    </main>
  );
}
