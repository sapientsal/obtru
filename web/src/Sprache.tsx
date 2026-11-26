import { useEffect, useRef, useState } from "react";

import { Kern } from "./Kern";
import { frage, SERVER_ADRESSE } from "./server";
import { Stimmen } from "./Stimmen";
import { betrag } from "./texte";
import { Tonanlage } from "./ton";

type Schritte = { ende_erkennen: number | null; denken: number | null; stimme: number | null; antwortzeit: number | null };
type Antwort = {
  frage: string; antwort: string; abgebrochen: boolean; fehler: string; vorbereitet: boolean;
  schritte: Schritte; kopf: string; kosten?: { summe: number; verworfen: number; ohne_preis: string[] };
};
type Uebersicht = {
  zuhoeren: { bereit: boolean };
  sprechen: { bereit: boolean; modelle: string[] };
  koepfe: { name: string; bereit: boolean }[];
};
type Stimme = { id: string; name: string; sprache: string };

const ZUSTAND: Record<string, string> = {
  aus: "TIPPE ZUM STARTEN", verbindet: "VERBINDE …", bereit: "ICH HÖRE", hoert: "HÖRT ZU",
  denkt: "DENKT NACH", spricht: "SPRICHT",
};
const sek = (wert: number | null) => (wert === null ? "–" : `${wert.toFixed(2).replace(".", ",")} s`);

/** Testseite für Etappe 2: sprechen, Antwort hören, Zeiten sehen. */
export function Sprache({ schluessel, zurueck }: { schluessel: string; zurueck: () => void }) {
  const [zustand, setZustand] = useState("aus");
  const [gehoert, setGehoert] = useState("");
  const [gesagt, setGesagt] = useState("");
  const [fehler, setFehler] = useState("");
  const [antworten, setAntworten] = useState<Antwort[]>([]);
  const [uebersicht, setUebersicht] = useState<Uebersicht | null>(null);
  const [stimmen, setStimmen] = useState<Stimme[]>([]);
  const [kopf, setKopf] = useState("claude");
  const [stimme, setStimme] = useState("");
  const [modell, setModell] = useState("");
  const [voreilig, setVoreilig] = useState(true);
  const [laufend, setLaufend] = useState(true);
  const [schwelleEnde, setSchwelleEnde] = useState(0.7);
  const [schwelleFrueh, setSchwelleFrueh] = useState(0.4);
  const [lage, setLage] = useState("");
  const [lageStand, setLageStand] = useState("");
  const leitung = useRef<WebSocket | null>(null);
  const anlage = useRef(new Tonanlage());

  useEffect(() => {
    frage<Uebersicht>("/sprache/anbieter", { schluessel }).then(setUebersicht, () => undefined);
    frage<Stimme[]>("/sprache/stimmen", { schluessel }).then(setStimmen, () => undefined);
    frage<{ text: string }>("/sprache/lage", { schluessel }).then((antwort) => setLage(antwort.text), () => undefined);
    return () => beende();
  }, [schluessel]);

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

  function beiMeldung(meldung: { art: string; text?: string; fertig?: boolean; abtastrate_antwort?: number } & Partial<Antwort>) {
    if (meldung.art === "bereit") {
      anlage.current.rateAntwort = meldung.abtastrate_antwort ?? 24000;
      setZustand("bereit");
    } else if (meldung.art === "hoert") {
      setZustand("hoert");
      setGehoert("");
    } else if (meldung.art === "gehoert") setGehoert(meldung.text ?? "");
    else if (meldung.art === "denkt") {
      setZustand("denkt");
      setGesagt("");
    } else if (meldung.art === "spricht") setZustand("spricht");
    else if (meldung.art === "antwort_text") setGesagt(meldung.text ?? "");
    else if (meldung.art === "stopp") anlage.current.stopp();
    else if (meldung.art === "antwort_fertig") {
      setAntworten((bisher) => [meldung as Antwort, ...bisher].slice(0, 30));
      setZustand("bereit");
    } else if (meldung.art === "fehler") setFehler(meldung.text ?? "Fehler");
  }

  async function starte() {
    setFehler("");
    setZustand("verbindet");
    anlage.current.wecke();
    try {
      const neu = new WebSocket(`${SERVER_ADRESSE.replace(/^http/, "ws")}/sprache/gespraech`);
      neu.binaryType = "arraybuffer";
      leitung.current = neu;
      neu.onopen = () => neu.send(JSON.stringify({
        schluessel, kopf, stimme: stimme || null, stimmenmodell: modell || null, voreilig, laufend,
        schwelle_ende: schwelleEnde, schwelle_frueh: schwelleFrueh,
      }));
      neu.onmessage = (ereignis) => {
        if (typeof ereignis.data === "string") beiMeldung(JSON.parse(ereignis.data));
        else anlage.current.spiele(ereignis.data as ArrayBuffer);
      };
      neu.onclose = () => beende();
      await anlage.current.starteMikrofon((ton) => {
        if (neu.readyState === WebSocket.OPEN) neu.send(ton.buffer as ArrayBuffer);
      });
    } catch (grund) {
      setFehler(grund instanceof Error ? `Mikrofon oder Verbindung: ${grund.message}` : "Das hat nicht geklappt");
      beende();
    }
  }

  async function speichereLage() {
    setLageStand("");
    try {
      await frage("/sprache/lage", { methode: "PUT", daten: { text: lage }, schluessel });
      setLageStand("Gespeichert. Gilt ab dem nächsten Start.");
    } catch (grund) {
      setLageStand(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
  }

  const laeuft = zustand !== "aus";
  const gemessen = antworten.filter((a) => a.schritte.antwortzeit !== null);
  const imZiel = gemessen.filter((a) => (a.schritte.antwortzeit ?? 9) < 1).length;

  return (
    <main className="seite">
      <div className="kopfzeile">
        <span className="etikett">SPRACH-TEST · {imZiel} VON {gemessen.length} UNTER 1 S</span>
        <button className="schlicht" type="button" onClick={zurueck}>ZURÜCK</button>
      </div>
      <button className={`kernknopf ${zustand}`} type="button" aria-label={laeuft ? "Gespräch beenden" : "Gespräch starten"}
        onClick={() => (laeuft ? beende() : void starte())}>
        <Kern groesse={204} />
      </button>
      <p className="hinweis" role="status">{ZUSTAND[zustand] ?? zustand.toUpperCase()}</p>
      {fehler && <p className="fehler" role="alert">{fehler}</p>}
      {(gehoert || gesagt) && (
        <section className="spalte">
          {gehoert && <p className="leise">Du: {gehoert}</p>}
          {gesagt && <p className="gesagt">{gesagt}</p>}
        </section>
      )}

      {antworten.length > 0 && (
        <section className="spalte">
          <h2 className="etikett">MESSWERTE · NEUESTE ZUERST</h2>
          {antworten.map((a, nummer) => (
            <div className="karte" key={antworten.length - nummer}>
              <div className="kartenkopf">
                <span>{a.frage}</span>
                <span className={`marke ${(a.schritte.antwortzeit ?? 9) < 1 ? "gut" : "schlecht"}`}>{sek(a.schritte.antwortzeit)}</span>
              </div>
              <dl className="werte">
                <dt>Ende erkannt</dt><dd>{sek(a.schritte.ende_erkennen)}</dd>
                <dt>Denken ({a.kopf}{a.vorbereitet ? ", vorbereitet" : ""})</dt><dd>{sek(a.schritte.denken)}</dd>
                <dt>Stimme</dt><dd>{sek(a.schritte.stimme)}</dd>
                {a.kosten && <><dt>Kosten dieser Antwort</dt><dd>{betrag(a.kosten.summe)}</dd></>}
              </dl>
              {a.abgebrochen && <span className="leise">{a.fehler || "Unterbrochen"}</span>}
            </div>
          ))}
        </section>
      )}

      <section className="spalte">
        <h2 className="etikett">EINSTELLUNGEN · GELTEN AB DEM NÄCHSTEN START</h2>
        <div className="karte">
          <label>Gesprächskopf
            <select value={kopf} onChange={(e) => setKopf(e.target.value)} disabled={laeuft}>
              {(uebersicht?.koepfe ?? [{ name: "claude", bereit: true }]).map((k) => (
                <option key={k.name} value={k.name} disabled={!k.bereit}>{k.name}{k.bereit ? "" : " (Schlüssel fehlt)"}</option>
              ))}
            </select>
          </label>
          <label>Stimme
            <select value={stimme} onChange={(e) => setStimme(e.target.value)} disabled={laeuft}>
              <option value="">Erste Stimme im Konto</option>
              {stimmen.map((s) => <option key={s.id} value={s.id}>{s.name}{s.sprache ? ` (${s.sprache})` : ""}</option>)}
            </select>
          </label>
          {!laeuft && (
            <Stimmen schluessel={schluessel} uebernommen={(id, name) => {
              setStimmen((bisher) => [{ id, name, sprache: "de" }, ...bisher.filter((s) => s.id !== id)]);
              setStimme(id);
            }} />
          )}
          <label>Stimmenmodell
            <select value={modell} onChange={(e) => setModell(e.target.value)} disabled={laeuft}>
              {(uebersicht?.sprechen.modelle ?? [""]).map((m) => <option key={m} value={m}>{m || "Standard"}</option>)}
            </select>
          </label>
          <label className="haken">
            <input type="checkbox" checked={laufend} onChange={(e) => setLaufend(e.target.checked)} disabled={laeuft} />
            Stimme laufend starten, statt auf den fertigen Satz zu warten
          </label>
          <label>Satzende erkennen: {schwelleEnde.toFixed(2).replace(".", ",")}
            <input type="range" min={0.5} max={0.9} step={0.05} value={schwelleEnde} disabled={laeuft}
              onChange={(e) => setSchwelleEnde(Number(e.target.value))} />
            <span className="leise">Links: antwortet schneller, fällt dir bei Denkpausen eher ins Wort. Rechts: wartet länger ab.</span>
          </label>
          <label className="haken">
            <input type="checkbox" checked={voreilig} onChange={(e) => setVoreilig(e.target.checked)} disabled={laeuft} />
            Antwort schon vorbereiten, wenn das Satzende wahrscheinlich ist
          </label>
          {voreilig && (
            <label>Früh vorbereiten ab: {Math.min(schwelleFrueh, schwelleEnde).toFixed(2).replace(".", ",")}
              <input type="range" min={0.3} max={0.9} step={0.05} value={Math.min(schwelleFrueh, schwelleEnde)} disabled={laeuft}
                onChange={(e) => setSchwelleFrueh(Number(e.target.value))} />
              <span className="leise">Links: denkt früher mit, verwirft öfter umsonst (kostet etwas mehr). Rechts: denkt später mit.</span>
            </label>
          )}
          {uebersicht && (!uebersicht.zuhoeren.bereit || !uebersicht.sprechen.bereit) && (
            <p className="fehler">Es fehlt ein Schlüssel für Zuhören oder Sprechen in Coolify.</p>
          )}
        </div>
      </section>

      <section className="spalte">
        <h2 className="etikett">WAS OBTRU ÜBER DICH WEISS (TEST)</h2>
        <textarea value={lage} onChange={(e) => setLage(e.target.value)} rows={8} maxLength={6000}
          aria-label="Deine Lage" placeholder="Wer du bist, woran du arbeitest, was diese Woche ansteht, worauf du wartest." />
        <button type="button" onClick={() => void speichereLage()}>Speichern</button>
        {lageStand && <p className="leise" role="status">{lageStand}</p>}
      </section>
    </main>
  );
}
