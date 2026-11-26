import { useCallback, useEffect, useRef, useState } from "react";

import { frage, holeBytes, sendeBytes } from "./server";
import { Testlaeufe } from "./Testlaeufe";
import { Tonanlage } from "./ton";
import { tippgefuehl } from "./uebergang";

type Satz = { nr: number; text: string; erwartet: string; aufgenommen: boolean; sekunden: number };

export const ERWARTET: Record<string, string> = {
  beantworten: "Das kann er aus deiner Lage beantworten.",
  nicht_wissen: "Das kann er nicht wissen. Er soll es sagen, statt zu raten.",
  vorbereiten: "Ein Auftrag. Er soll vorbereiten und auf die Freigabe verweisen.",
  nachfragen: "Das ist unklar. Er soll kurz nachfragen.",
};

/** Die festen Testsätze nacheinander einsprechen, dann den Test laufen lassen. */
export function Testsaetze({ schluessel, zurueck }: { schluessel: string; zurueck: () => void }) {
  const [saetze, setSaetze] = useState<Satz[]>([]);
  const [stelle, setStelle] = useState(0);
  const [nimmtAuf, setNimmtAuf] = useState(false);
  const [meldung, setMeldung] = useState("");
  const anlage = useRef(new Tonanlage());
  const stuecke = useRef<Int16Array[]>([]);

  const lade = useCallback(async (springe: boolean) => {
    const liste = await frage<Satz[]>("/sprache/testsaetze", { schluessel });
    setSaetze(liste);
    if (springe) setStelle(Math.max(0, liste.findIndex((satz) => !satz.aufgenommen)));
  }, [schluessel]);

  useEffect(() => {
    lade(true).catch((grund: Error) => setMeldung(grund.message));
    const jetzt = anlage.current;
    return () => jetzt.ruhe();
  }, [lade]);

  const satz = saetze[stelle];
  const fertig = saetze.filter((s) => s.aufgenommen).length;

  async function starte() {
    setMeldung("");
    stuecke.current = [];
    tippgefuehl();
    try {
      await anlage.current.starteMikrofon((ton) => stuecke.current.push(ton.slice()));
      setNimmtAuf(true);
    } catch (grund) {
      setMeldung(grund instanceof Error ? `Mikrofon: ${grund.message}` : "Das Mikrofon ließ sich nicht starten");
    }
  }

  async function stoppe() {
    anlage.current.ruhe();
    setNimmtAuf(false);
    const laenge = stuecke.current.reduce((summe, stueck) => summe + stueck.length, 0);
    const ton = new Int16Array(laenge);
    let ort = 0;
    for (const stueck of stuecke.current) {
      ton.set(stueck, ort);
      ort += stueck.length;
    }
    try {
      await sendeBytes(`/sprache/testsaetze/${satz.nr}/aufnahme`, ton.buffer as ArrayBuffer, schluessel);
      await lade(false);
      setStelle((jetzt) => Math.min(jetzt + 1, saetze.length - 1));
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das Speichern hat nicht geklappt");
    }
  }

  async function hoere() {
    setMeldung("");
    try {
      const ton = await holeBytes(`/sprache/testsaetze/${satz.nr}/aufnahme`, schluessel);
      anlage.current.wecke();
      anlage.current.rateAntwort = 16000;
      anlage.current.stopp();
      anlage.current.spiele(ton);
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das Abspielen hat nicht geklappt");
    }
  }

  async function loescheAlle() {
    if (!window.confirm("Alle deine Aufnahmen löschen?")) return;
    await frage("/sprache/testsaetze/aufnahmen", { methode: "DELETE", schluessel }).catch(() => undefined);
    await lade(true);
  }

  return (
    <main className="seite">
      <div className="kopfzeile">
        <span className="etikett">TESTSÄTZE · {fertig} VON {saetze.length} EINGESPROCHEN</span>
        <button className="schlicht" type="button" onClick={zurueck}>ZURÜCK</button>
      </div>
      <div className="balkenleiste" aria-hidden="true">
        {saetze.map((s, i) => <span key={s.nr} className={`${s.aufgenommen ? "voll" : ""} ${i === stelle ? "hier" : ""}`} />)}
      </div>

      {satz && (
        <section className="spalte">
          <span className="etikett">SATZ {satz.nr} VON {saetze.length}{satz.aufgenommen ? ` · AUFGENOMMEN (${String(satz.sekunden).replace(".", ",")} S)` : ""}</span>
          <p className="testsatz">{satz.text}</p>
          <p className="leise">{ERWARTET[satz.erwartet]}</p>
          <button className={`haupt aufnahme ${nimmtAuf ? "laeuft" : ""}`} type="button"
            onClick={() => (nimmtAuf ? void stoppe() : void starte())}>
            {nimmtAuf ? "Fertig, speichern" : satz.aufgenommen ? "Neu aufnehmen" : "Aufnehmen"}
          </button>
          <div className="knopfreihe">
            <button type="button" disabled={nimmtAuf || stelle === 0} onClick={() => setStelle(stelle - 1)}>Zurück</button>
            <button type="button" disabled={nimmtAuf || !satz.aufgenommen} onClick={() => void hoere()}>Anhören</button>
            <button type="button" disabled={nimmtAuf || stelle >= saetze.length - 1} onClick={() => setStelle(stelle + 1)}>Weiter</button>
          </div>
          <p className="leise">Sprich so, wie du im Alltag redest. Tippe erst auf „Fertig“, wenn der Satz ganz zu Ende ist.</p>
          {meldung && <p className="fehler" role="alert">{meldung}</p>}
        </section>
      )}

      <Testlaeufe schluessel={schluessel} eingesprochen={fertig} gesperrt={nimmtAuf} />

      <section className="spalte">
        <p className="leise">Deine Aufnahmen liegen auf dem Obtru-Server, nur für dein Konto, nur in der Test-Umgebung.</p>
        <button className="gefahr" type="button" disabled={fertig === 0 || nimmtAuf} onClick={() => void loescheAlle()}>Alle Aufnahmen löschen</button>
      </section>
    </main>
  );
}
