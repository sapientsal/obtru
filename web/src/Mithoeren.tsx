import { useEffect, useRef, useState } from "react";

import { SERVER_ADRESSE } from "./server";
import { istStille, Tonanlage } from "./ton";
import { tippgefuehl } from "./uebergang";

export type Quelle = "vor_ort" | "rechner" | "anruf" | "anruf_rechner";
type Eigenschaften = { schluessel: string; quelle?: Quelle; zurueck: () => void; fertig: (meeting: string) => void };
type Zustand = "bereit" | "verbindet" | "laeuft" | "endet" | "leer";
type Wachhalter = { release: () => Promise<void> };

const BALKEN = [0.5, 0.8, 0.6, 1, 0.7, 0.9, 0.55, 0.85, 0.65, 0.95, 0.6];
const zwei = (zahl: number) => String(zahl).padStart(2, "0");

/** Dauer wie 12:34 aus Sekunden. */
export function dauerText(sekunden: number): string {
  return `${zwei(Math.floor(sekunden / 60))}:${zwei(sekunden % 60)}`;
}

/** Meeting vor Ort: Obtru hört mit, schreibt mit und sagt nichts. Für alle im Raum deutlich sichtbar. */
export function Mithoeren({ schluessel, quelle = "vor_ort", zurueck, fertig }: Eigenschaften) {
  const online = quelle === "rechner" || quelle === "anruf_rechner";
  const anruf = quelle === "anruf" || quelle === "anruf_rechner";
  const [einverstanden, setEinverstanden] = useState(false);
  const [zustand, setZustand] = useState<Zustand>("bereit");
  const [fehler, setFehler] = useState("");
  const [zeilen, setZeilen] = useState<string[]>([]);
  const [gerade, setGerade] = useState("");
  const [sekunden, setSekunden] = useState(0);
  const [pegel, setPegel] = useState(0);
  const [still, setStill] = useState(false);
  const anlage = useRef(new Tonanlage());
  const leitung = useRef<WebSocket | null>(null);
  const wach = useRef<Wachhalter | null>(null);

  function raeumeAuf() {
    anlage.current.ruhe();
    void wach.current?.release().catch(() => undefined);
    wach.current = null;
  }

  useEffect(() => () => { leitung.current?.close(); raeumeAuf(); }, []);
  useEffect(() => {
    if (zustand !== "laeuft") return;
    const beginn = Date.now();
    const uhr = window.setInterval(() => setSekunden(Math.floor((Date.now() - beginn) / 1000)), 500);
    let zuletztTon = Date.now();
    const messer = window.setInterval(() => {
      const jetzt = anlage.current.pegel().mikrofon;
      setPegel(jetzt);
      if (!istStille(jetzt)) zuletztTon = Date.now();
      setStill(Date.now() - zuletztTon > 6000);
    }, 120);
    // Wird der Bildschirm kurz aus- und wieder angeschaltet, braucht es das Wachhalten neu.
    const wieder = () => { if (document.visibilityState === "visible") void halteWach(); };
    document.addEventListener("visibilitychange", wieder);
    return () => { window.clearInterval(uhr); window.clearInterval(messer); document.removeEventListener("visibilitychange", wieder); };
  }, [zustand]);

  async function halteWach() {
    try {
      const sperre = (navigator as Navigator & { wakeLock?: { request: (art: "screen") => Promise<Wachhalter> } }).wakeLock;
      wach.current = (await sperre?.request("screen")) ?? null;
    } catch {
      /* nicht jedes Gerät kann den Bildschirm wach halten */
    }
  }

  function beiMeldung(meldung: { art: string; text?: string; fertig?: boolean; meeting?: string | null }) {
    if (meldung.art === "bereit") setZustand("laeuft");
    else if (meldung.art === "zeile") {
      if (meldung.fertig) {
        setZeilen((bisher) => [...bisher, meldung.text ?? ""].slice(-40));
        setGerade("");
      } else setGerade(meldung.text ?? "");
    } else if (meldung.art === "ende") {
      raeumeAuf();
      if (meldung.meeting) fertig(meldung.meeting);
      else setZustand("leer");
    } else if (meldung.art === "fehler") {
      setFehler(meldung.text ?? "Fehler");
      raeumeAuf();
      setZustand("bereit");
    }
  }

  const getrennt = quelle === "anruf_rechner";          // beim Anruf am Rechner: Mikrofon und Tab als getrennte Kanäle

  async function starte() {
    setFehler("");
    setZustand("verbindet");
    tippgefuehl();
    anlage.current.wecke();
    try {
      const schicke = (ton: Int16Array) => {
        if (leitung.current?.readyState === WebSocket.OPEN) leitung.current.send(ton.buffer as ArrayBuffer);
      };
      // Erst der Ton, dann die Verbindung: Bricht man das Teilen ab, entsteht gar kein Meeting.
      if (online) await anlage.current.starteRechnerTon(schicke, () => beendeRef.current(), getrennt);
      const neu = new WebSocket(`${SERVER_ADRESSE.replace(/^http/, "ws")}/meetings/mithoeren`);
      neu.binaryType = "arraybuffer";
      leitung.current = neu;
      neu.onopen = () => neu.send(JSON.stringify({ schluessel, quelle, kanaele: getrennt ? 2 : 1 }));
      neu.onmessage = (ereignis) => { if (typeof ereignis.data === "string") beiMeldung(JSON.parse(ereignis.data)); };
      neu.onclose = () => setZustand((jetzt) => {
        if (jetzt === "laeuft") setFehler(`Die Verbindung ist abgerissen. Was bis dahin mitgeschrieben wurde, ist gespeichert und wird sortiert. Du findest es unter ${anruf ? "Anrufe" : "Heute"}.`);
        return jetzt === "laeuft" || jetzt === "verbindet" ? "bereit" : jetzt;
      });
      if (!online) await anlage.current.starteMikrofon(schicke, true);
      await halteWach();
    } catch (grund) {
      const abgebrochen = grund instanceof Error && grund.name === "NotAllowedError";
      setFehler(abgebrochen ? (online ? "Du hast nichts geteilt. Ohne den Ton des Meetings kann ich nicht mitschreiben." : "Ohne Mikrofon kann ich nicht mitschreiben.")
        : grund instanceof Error ? grund.message : "Das hat nicht geklappt");
      leitung.current?.close();
      raeumeAuf();
      setZustand("bereit");
    }
  }

  function beende() {
    setZustand("endet");
    anlage.current.ruhe();
    if (leitung.current?.readyState === WebSocket.OPEN) leitung.current.send(JSON.stringify({ art: "ende" }));
    else setZustand("bereit");
  }

  const beendeRef = useRef(beende);
  beendeRef.current = beende;

  const laeuft = zustand === "laeuft" || zustand === "endet";
  return (
    <main className="seite mithoeren">
      <div className="kopfzeile">
        <span className="etikett">{anruf ? "ANRUF" : "MEETING"} · {anruf ? (online ? "TELEFON IM BROWSER" : "TELEFON AUF LAUTSPRECHER") : online ? "ONLINE" : "VOR ORT"}</span>
        {!laeuft && <button className="schlicht" type="button" onClick={zurueck}>SCHLIESSEN</button>}
      </div>

      {!laeuft ? (
        <>
          <h1 className="links">{zustand === "leer" ? "Ich habe nichts gehört" : anruf ? "Anruf aufnehmen" : online ? "Online-Meeting mithören" : "Meeting mithören"}</h1>
          {anruf ? (
            <>
              <p className="leise">Starte die Aufnahme, bevor du wählst. Ich schreibe mit und sage nichts. Danach bekommst du eine Auswertung nur für dich: was gut lief, was besser geht, was für ein Kunde das war und was daraus folgt.</p>
              <ul className="hinweise">
                {online
                  ? <li>Für eine Telefonanlage im Browser (etwa Aircall oder CloudTalk im Tab). Nach „Aufnahme starten“ fragt der Browser, was du teilen willst: Wähle den Tab mit der Telefonanlage und setze den Haken bei „Tab-Audio teilen“. Nimm ein Headset.</li>
                  : <li>Stell das Telefon auf Lautsprecher und leg es neben dieses Gerät. Je ruhiger der Raum, desto besser verstehe ich euch beide.</li>}
                <li>Sag deinem Gesprächspartner gleich am Anfang, dass du das Gespräch aufnimmst, und warte auf sein Ja. Ohne sein Einverständnis darfst du nicht aufnehmen.</li>
                <li>Lass diese Seite offen. Der Ton wird nach der Auswertung gelöscht, es bleibt nur die Mitschrift. Die Auswertung siehst nur du.</li>
              </ul>
              <label className="hakenzeile"><input type="checkbox" checked={einverstanden} onChange={(e) => setEinverstanden(e.target.checked)} />
                <span>Ich sage meinem Gesprächspartner, dass ich aufnehme, und nehme nur mit seinem Einverständnis auf.</span></label>
            </>
          ) : online ? (
            <>
              <p className="leise">Für Teams, Zoom oder Meet im Browser. Ich schreibe mit und sage nichts. Danach lege ich dir vor, was entschieden wurde und wer was erledigt.</p>
              <ul className="hinweise">
                <li>Öffne das Meeting in einem eigenen Tab. Nach „Mithören starten“ fragt der Browser, was du teilen willst: Wähle den Tab mit dem Meeting und setze den Haken bei „Tab-Audio teilen“.</li>
                <li>Sag den anderen, dass ich mithöre. Für sie ist es sonst nicht sichtbar.</li>
                <li>Nimm am besten ein Headset. Über Lautsprecher höre ich die anderen doppelt.</li>
                <li>Lass diese Seite offen. Der Ton wird nach der Auswertung gelöscht, es bleibt nur die Mitschrift.</li>
              </ul>
            </>
          ) : (
            <>
              <p className="leise">Leg das Handy in die Mitte des Tisches. Ich schreibe mit und sage nichts. Danach lege ich dir vor, was entschieden wurde und wer was erledigt.</p>
              <ul className="hinweise">
                <li>Sag allen im Raum, dass ich mithöre. Der Bildschirm zeigt es deutlich an.</li>
                <li>Lass diese Seite offen und das Handy an. Wird es gesperrt oder wechselst du die App, hört das Mitschreiben auf.</li>
                <li>Der Ton wird nach der Auswertung gelöscht. Es bleibt nur die Mitschrift.</li>
              </ul>
            </>
          )}
          {fehler && <p className="fehler" role="alert">{fehler}</p>}
          <button className="haupt breit unten" type="button" disabled={zustand === "verbindet" || (anruf && !einverstanden)} onClick={() => void starte()}>
            {zustand === "verbindet" ? "Verbinde …" : anruf ? "Aufnahme starten" : "Mithören starten"}
          </button>
        </>
      ) : (
        <>
          <div className="hoertmit" role="status">
            <span className="rot" />
            <span><strong>{anruf ? "Obtru nimmt auf" : "Obtru hört mit"}</strong><span>{anruf ? (online ? "Dein Mikrofon und der Ton der Telefonanlage" : "Dein Mikrofon und der Lautsprecher des Telefons") : online ? "Dein Mikrofon und der Ton des Meetings" : "Für alle im Raum sichtbar"} · {dauerText(sekunden)}</span></span>
          </div>
          <div className="pegelbalken" aria-hidden="true">
            {BALKEN.map((anteil, nr) => <span key={nr} style={{ transform: `scaleY(${Math.max(0.12, Math.min(1, pegel * 6 * anteil))})` }} />)}
          </div>
          <span className="etikett links">MITSCHRIFT · NAMEN ORDNE ICH DANACH ZU</span>
          <div className="livezeilen">
            {still && <p className="fehler" role="alert">Vom Mikrofon kommt kein Ton an. Prüf in den Einstellungen des Browsers, ob das richtige Mikrofon gewählt und nicht stummgeschaltet ist.</p>}
            {zeilen.length === 0 && !gerade && !still && <p className="leise">Noch nichts gehört.</p>}
            {zeilen.slice(-7).map((zeile, nr) => <p key={zeilen.length - nr}>{zeile}</p>)}
            {gerade && <p className="gerade">{gerade}</p>}
          </div>
          <button className="beenden unten" type="button" disabled={zustand === "endet"} onClick={beende}>
            {zustand === "endet" ? "Wird beendet …" : anruf ? "Anruf beenden und auswerten" : "Meeting beenden und sortieren"}
          </button>
        </>
      )}
    </main>
  );
}
