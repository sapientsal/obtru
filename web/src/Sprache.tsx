import { type ReactNode, useEffect, useRef, useState } from "react";

import { Einstellungen, STANDARD, type Wahl } from "./Einstellungen";
import { AgentenPlaetze, AgentenReihe, Ergebnisse, useGespraechsarbeit } from "./GespraechAgenten";
import { Figur } from "./Figur";
import { TerminVorschlaege } from "./Termine";
import { SuchplanImGespraech } from "./Leads";
import { merke, type Messpunkt, zeichne } from "./kernwirkung";
import { type Antwort, Messwerte, schnell, sek } from "./Messwerte";
import { Schublade } from "./Schublade";
import { frage, SERVER_ADRESSE } from "./server";
import { Tonanlage } from "./ton";
import { tippgefuehl } from "./uebergang";
import { gesprocheneWoerter, woerterBisZeichen } from "./woerter";

const ZUSTAND: Record<string, string> = {
  aus: "Tipp auf mich und sprich", verbindet: "Verbinde …", bereit: "Ich höre", hoert: "Ich höre zu", denkt: "Ich denke nach", spricht: "",
};
type Meldung = { art: string; text?: string; zeichen?: number | null; abtastrate_antwort?: number; mails?: string[]; vorschlag?: string; auftrag?: string; adresse?: string; name?: string } & Partial<Antwort>;

/** Was Obtru zeigt, wenn ein Anruf das Mikrofon belegt. */
export const BELEGT = "Ich komme gerade nicht ans Mikrofon, etwa weil ein Anruf es belegt. Schreib mir einfach, ich antworte hier.";

/** Das Gespräch mit Obtru: Kern, was du sagst, was er antwortet. */
type Eigenschaften = {
  schluessel: string; zurueck: () => void; modus?: "gespraech" | "kennenlernen" | "nacherzaehlen"; ersteFrage?: string;
  zuAngeboten?: () => void; seitlich?: boolean;
  /** Am Arbeitsplatz (Entscheidung 045) steht das Gespräch in der Mitte: mit Begrüßung, Feld zum Tippen und den Agenten unten. */
  platz?: boolean; ruhe?: ReactNode; zuAgenten?: () => void; beiLaeuft?: (laeuft: boolean) => void;
  /** Die Agenten haben etwas begonnen oder beendet: Der Arbeitsplatz lädt dann neu, statt in kurzem Takt zu fragen. */
  beiArbeit?: () => void;
};

export function Sprache({ schluessel, zurueck, modus = "gespraech", ersteFrage, zuAngeboten, seitlich = false, platz = false, ruhe, zuAgenten, beiLaeuft, beiArbeit }: Eigenschaften) {
  const frageOffen = useRef(ersteFrage);
  const [zustand, setZustand] = useState("aus");
  const [gehoert, setGehoert] = useState("");
  const [gesagt, setGesagt] = useState("");
  const [hell, setHell] = useState(0);
  const [verlauf, setVerlauf] = useState<{ du: string; obtru: string }[]>([]);      // was vorher gesagt wurde, zum Nachlesen
  const [fehler, setFehler] = useState("");
  const [mailsZeigen, setMailsZeigen] = useState(false);
  const [belegt, setBelegt] = useState(false);
  const [termin, setTermin] = useState<string | null>(null);
  const [suchplan, setSuchplan] = useState<string | null>(null);
  const [seite, setSeite] = useState<{ adresse: string; name: string } | null>(null);     // eine Seite, die Obtru als Link hinlegt
  const [tippen, setTippen] = useState(false);
  const [getippt, setGetippt] = useState("");
  const [freigabe, setFreigabe] = useState<{ mails: string[]; text: string; stand: "frage" | "sendet" | "fehler"; meldung?: string } | null>(null);
  const [antworten, setAntworten] = useState<Antwort[]>([]);
  const [wahl, setWahl] = useState<Wahl>(STANDARD);
  const [blatt, setBlatt] = useState<"" | "messwerte" | "einstellungen">("");
  const leitung = useRef<WebSocket | null>(null);
  const anlage = useRef(new Tonanlage());
  const kern = useRef<HTMLDivElement>(null);
  const leinwand = useRef<HTMLCanvasElement>(null);
  const zustandBezug = useRef(zustand);
  zustandBezug.current = zustand;
  const zeichenBis = useRef<number | null>(null);
  const woerter = gesagt ? gesagt.split(/\s+/) : [];
  const woerterBezug = useRef(woerter);
  woerterBezug.current = woerter;
  const wechsel = useRef({ du: "", obtru: "" });
  wechsel.current = { du: gehoert, obtru: gesagt };
  const worte = useRef<HTMLDivElement>(null);

  useEffect(() => () => beende(), []);
  // Wer eine Frage antippt (etwa „Vorlesen“ beim Briefing), will gleich die Antwort hören, ohne noch auf den Kern zu tippen.
  // Lässt der Browser das ohne zweites Tippen nicht zu, bleibt der Kern zum Antippen.
  useEffect(() => { if (ersteFrage) void starte(); }, []);  // eslint-disable-line react-hooks/exhaustive-deps

  // Die gemerkte Wahl laden: Stimme und Regler bleiben über Neuladen und Geräte hinweg.
  useEffect(() => {
    frage<Partial<Wahl>>("/sprache/wahl", { schluessel }).then(
      (gemerkt) => setWahl((bisher) => ({ ...bisher, ...gemerkt })), () => undefined);
  }, [schluessel]);

  function aendereWahl(teil: Partial<Wahl>) {
    setWahl((bisher) => {
      const neu = { ...bisher, ...teil };
      void frage("/sprache/wahl", { methode: "PUT", daten: neu, schluessel }).catch(() => undefined);
      return neu;
    });
  }

  // Der Kern folgt der Stimme, der Text läuft mit. Läuft neben React, damit nichts ruckelt.
  useEffect(() => {
    let bild = 0;
    let weich = 0;
    const verlauf: Messpunkt[] = [];
    const ruhig = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    const male = () => {
      const pegel = anlage.current.pegel();
      const spricht = zustandBezug.current === "spricht";
      const ziel = Math.min(1, spricht ? pegel.antwort * 4 : pegel.mikrofon * 6);
      weich += (ziel - weich) * (ziel > weich ? 0.5 : 0.12);
      kern.current?.style.setProperty("--pegel", weich.toFixed(3));
      const t = performance.now() / 1000;
      merke(verlauf, t, weich);
      if (leinwand.current && !ruhig) zeichne(leinwand.current, zustandBezug.current, t, weich, verlauf);
      const zeichen = anlage.current.gesprocheneZeichen();
      setHell(zeichen === null
        ? gesprocheneWoerter(woerterBezug.current, anlage.current.fortschritt())
        : woerterBisZeichen(woerterBezug.current, zeichen));
      bild = requestAnimationFrame(male);
    };
    bild = requestAnimationFrame(male);
    return () => cancelAnimationFrame(bild);
  }, []);

  function beende() {
    const alt = leitung.current;
    leitung.current = null;
    if (alt) {
      alt.onclose = null;
      alt.close();
    }
    anlage.current.ruhe();
    setZustand("aus");
  }

  function beiMeldung(meldung: Meldung) {
    if (meldung.art === "bereit") {
      anlage.current.rateAntwort = meldung.abtastrate_antwort ?? 24000;
      setZustand("bereit");
    } else if (meldung.art === "hoert") {
      setZustand("hoert");
      setGehoert("");
    } else if (meldung.art === "gehoert") setGehoert(meldung.text ?? "");
    else if (meldung.art === "denkt") {
      setZustand("denkt");
      const alt = wechsel.current;
      if (alt.obtru) setVerlauf((bisher) => [...bisher, alt].slice(-12));
      setGesagt("");
      anlage.current.neueAntwort();
    } else if (meldung.art === "ton") zeichenBis.current = meldung.zeichen ?? null;
    else if (meldung.art === "spricht") setZustand("spricht");
    else if (meldung.art === "antwort_text") setGesagt(meldung.text ?? "");
    else if (meldung.art === "stopp") anlage.current.stopp();
    else if (meldung.art === "still") setZustand("bereit");              // die Person hat nur „Stopp“ gesagt: Obtru schweigt
    else if (meldung.art === "antwort_fertig") {
      setAntworten((bisher) => [meldung as Antwort, ...bisher].slice(0, 30));
      setZustand((jetzt) => (jetzt === "hoert" ? jetzt : "bereit"));
    } else if (meldung.art === "fehler") setFehler(meldung.text ?? "Fehler");
    else if (meldung.art === "oeffne") setMailsZeigen(true);
    else if (meldung.art === "seite" && meldung.adresse?.startsWith("https://")) setSeite({ adresse: meldung.adresse, name: meldung.name ?? meldung.adresse });
    else if (meldung.art === "suchplan" && meldung.auftrag) setSuchplan(meldung.auftrag);   // ein Suchplan zum Ja
    else if (meldung.art === "termin" && meldung.vorschlag) setTermin(meldung.vorschlag);   // ein Terminvorschlag zum Ja       // Obtru bietet an, die Mails an Händler zu öffnen
    else if (meldung.art === "freigabe" && meldung.mails?.length) setFreigabe({ mails: meldung.mails, text: meldung.text ?? "Senden?", stand: "frage" });
  }

  async function starte() {
    setFehler("");
    setZustand("verbindet");
    tippgefuehl();
    anlage.current.wecke();
    try {
      const neu = new WebSocket(`${SERVER_ADRESSE.replace(/^http/, "ws")}/sprache/gespraech`);
      neu.binaryType = "arraybuffer";
      leitung.current = neu;
      const ersteFrage = frageOffen.current;       // vor dem Öffnen merken: Sie wird gleich danach geleert
      neu.onopen = () => neu.send(JSON.stringify({
        schluessel, kopf: wahl.kopf, stimme: wahl.stimme || null, stimmenmodell: wahl.modell || null,
        voreilig: wahl.voreilig, laufend: wahl.laufend,
        schwelle_ende: wahl.schwelleEnde, schwelle_frueh: wahl.schwelleFrueh, modus, frage: ersteFrage,
      }));
      frageOffen.current = undefined;           // die angetippte Frage wird nur einmal gestellt
      neu.onmessage = (ereignis) => {
        if (typeof ereignis.data === "string") beiMeldung(JSON.parse(ereignis.data));
        else anlage.current.spiele(ereignis.data as ArrayBuffer, zeichenBis.current);
      };
      neu.onclose = () => beende();
      try {
        await anlage.current.starteMikrofon((ton) => {
          if (neu.readyState === WebSocket.OPEN) neu.send(ton.buffer as ArrayBuffer);
        }, false, (jetzt) => { setBelegt(jetzt); if (jetzt) setTippen(true); });
      } catch {
        setBelegt(true);                          // kein Mikrofon (etwa im Anruf): Das Gespräch läuft schriftlich weiter
        setTippen(true);
      }
    } catch (grund) {
      setFehler(grund instanceof Error ? `Mikrofon oder Verbindung: ${grund.message}` : "Das hat nicht geklappt");
      beende();
    }
  }

  function schicke() {
    const text = getippt.trim();
    if (!text) return;
    setGetippt("");
    const offen = leitung.current;
    if (offen && offen.readyState === WebSocket.OPEN) offen.send(JSON.stringify({ art: "getippt", text }));
    else {
      frageOffen.current = text;                  // noch kein Gespräch: Es beginnt mit dieser Frage
      void starte();
    }
  }

  const laeuft = zustand !== "aus";
  const arbeit = useGespraechsarbeit(schluessel, laeuft, !platz);
  const bewegung = `${arbeit.agenten.filter((a) => a.laeuft.length).length}/${arbeit.fertig.length}`;
  useEffect(() => beiArbeit?.(), [bewegung, beiArbeit]);
  useEffect(() => beiLaeuft?.(laeuft), [laeuft, beiLaeuft]);
  const hoehe = verlauf.length + arbeit.fertig.length + arbeit.entwuerfe.length;
  useEffect(() => { worte.current?.scrollTo({ top: worte.current.scrollHeight, behavior: "smooth" }); }, [hoehe, gesagt]);
  const letzte = antworten[0];
  const gemessen = antworten.filter((a) => a.schritte.antwortzeit !== null);

  const still = platz && !laeuft && !gesagt && verlauf.length === 0;          // noch nichts gesagt: Obtru begrüßt
  const feld = (
    <form className="tippfeld" onSubmit={(e) => { e.preventDefault(); schicke(); }}>
      <input value={getippt} onChange={(e) => setGetippt(e.target.value)} aria-label="Tippen statt sprechen" enterKeyHint="send"
        placeholder={platz ? "Schreib mir, oder tipp auf mich und sprich …" : "Schreib mir, statt zu sprechen …"} />
      <button className="haupt klein" type="submit" disabled={!getippt.trim()}>Senden</button>
    </form>
  );

  return (
    <main className={`seite gespraech${platz ? " platz" : ""}${still ? " still" : ""}`}>
      <div className="kopfzeile">
        <button className="schlicht zeit" type="button" onClick={() => setBlatt("messwerte")} aria-label="Messwerte öffnen">
          <span className={`punkt ${laeuft ? "an" : ""}`} />
          {letzte ? (
            <span className={schnell(letzte) ? "gut" : "langsam"}>{sek(letzte.schritte.antwortzeit)}</span>
          ) : (modus === "kennenlernen" ? "KENNENLERNEN" : modus === "nacherzaehlen" ? "MEETING NACHERZÄHLEN" : laeuft ? "VERBUNDEN" : "BEREIT")}
          {gemessen.length > 0 && !platz && <span> · {gemessen.filter(schnell).length}/{gemessen.length} UNTER 1 S</span>}
        </button>
        {platz ? <button className="schlicht" type="button" onClick={() => setBlatt("einstellungen")}>Stimme und Tempo</button>
          : <button className="schlicht" type="button" onClick={zurueck}>{seitlich ? "SCHLIESSEN" : "ZURÜCK"}</button>}
      </div>

      <div className="buehne">
        <button className="kernknopf" type="button" aria-label={laeuft ? "Gespräch beenden" : "Gespräch starten"}
          onClick={() => (laeuft ? beende() : void starte())}>
          <Figur groesse={platz ? (still ? 190 : 150) : seitlich ? 170 : "min(56vw, 240px)"} zustand={zustand === "aus" ? "ruht" : zustand} bezug={kern} />
        </button>
        <p className="hinweis" role="status">{ZUSTAND[zustand] ?? zustand}</p>
        {still && ruhe}
        {!platz && <AgentenReihe agenten={arbeit.agenten} />}
        {belegt && laeuft && <p className="belegt" role="status">{BELEGT}</p>}
        {!platz && ((tippen || belegt) ? feld : <button className="schlicht" type="button" onClick={() => setTippen(true)}>Lieber tippen?</button>)}
        {freigabe && (
          <div className="karte spalte freigabekarte" role="dialog" aria-label="Mails senden">
            <strong>{freigabe.stand === "sendet" ? "Geht raus. Ich sende nacheinander aus deinem Gmail, mit Kopie an HubSpot." : freigabe.text}</strong>
            {freigabe.stand === "fehler" && <span className="fehler">{freigabe.meldung}</span>}
            {freigabe.stand === "frage" && (
              <div className="knopfreihe zwei">
                <button type="button" onClick={() => setFreigabe(null)}>Nein</button>
                <button className="haupt klein" type="button" onClick={() => {
                  frage("/angebote/mails/freigeben", { methode: "POST", daten: { mails: freigabe.mails }, schluessel }).then(
                    () => setFreigabe({ ...freigabe, stand: "sendet" }),
                    (grund: Error) => setFreigabe({ ...freigabe, stand: "fehler", meldung: grund.message }));
                }}>Ja, senden</button>
              </div>
            )}
            {freigabe.stand !== "frage" && <button className="schlicht" type="button" onClick={() => setFreigabe(null)}>Schließen</button>}
          </div>
        )}
        {seite && <div className="terminimgespraech"><a className="knopf haupt" href={seite.adresse} target="_blank" rel="noreferrer noopener">{seite.name} öffnen</a></div>}
        {suchplan && <div className="terminimgespraech"><SuchplanImGespraech key={suchplan} schluessel={schluessel} id={suchplan} /></div>}
        {termin && <div className="terminimgespraech"><TerminVorschlaege key={termin} schluessel={schluessel} nur={termin} /></div>}
        {mailsZeigen && zuAngeboten && (
          <button className="haupt" type="button" onClick={() => { if (!seitlich) beende(); zuAngeboten(); }}>Mails an Händler ansehen</button>
        )}
        {ersteFrage && !laeuft && !gesagt && (
          <p className="leise mitte">Deine Frage: „{ersteFrage}“<br />Tippe auf den Kern, dann antworte ich.</p>
        )}
        {modus === "nacherzaehlen" && !laeuft && !gesagt && (
          <p className="leise mitte">Erzähl, was besprochen wurde: was entschieden ist, wer was erledigt und bis wann. Wenn du fertig bist, tippe auf Zurück. Dann lege ich dir das Ergebnis zur Freigabe vor.</p>
        )}
        {modus === "kennenlernen" && !laeuft && !gesagt && (
          <p className="leise mitte">Ich stelle dir ein paar Fragen. Du kannst jederzeit aufhören, ich merke mir, was du bis dahin erzählt hast.</p>
        )}
        {fehler && <p className="fehler" role="alert">{fehler}</p>}
      </div>

      <div className="worte" aria-live="polite" ref={worte}>
        {verlauf.map((w, i) => <div className="frueher" key={i}>{w.du && <p className="du">{w.du}</p>}<p>{w.obtru}</p></div>)}
        {gehoert && <p className="du">{gehoert}</p>}
        {woerter.length > 0 && (
          <p className="gesagt">
            {woerter.map((wort, i) => <span key={i} className={i < hell ? "gesprochen" : ""}>{wort} </span>)}
          </p>
        )}
        <Ergebnisse schluessel={schluessel} arbeit={arbeit} ohneEntwuerfe={platz} />
      </div>
      {platz && feld}
      {platz && <AgentenPlaetze agenten={arbeit.agenten} fertig={arbeit.fertig} oeffne={zuAgenten} />}

      {!platz && <button className="schlicht unten" type="button" onClick={() => setBlatt("einstellungen")}>EINSTELLUNGEN</button>}

      <Schublade offen={blatt === "messwerte"} titel="Messwerte" schliesse={() => setBlatt("")}>
        <Messwerte antworten={antworten} />
      </Schublade>
      <Schublade offen={blatt === "einstellungen"} titel="Einstellungen" schliesse={() => setBlatt("")}>
        <Einstellungen schluessel={schluessel} wahl={wahl} laeuft={laeuft}
          aendere={aendereWahl} />
      </Schublade>
    </main>
  );
}
