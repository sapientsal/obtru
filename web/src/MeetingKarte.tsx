import { useState } from "react";

import { frage } from "./server";
import { vorWann } from "./texte";
import { kannRechnerTon } from "./ton";

export type MeetingKurz = { id: string; titel: string; art: string; status: string; schritt: string | null; erstellt_am: string; punkte: number };
type Eigenschaften = {
  schluessel: string; meetings: MeetingKurz[]; quellen: string[];
  nacherzaehlen: () => void; oeffne: (id: string) => void; mithoeren: (quelle: "vor_ort" | "rechner") => void;
};

const STATUS: Record<string, string> = { wird_sortiert: "wird sortiert", bereit: "braucht dein Ja", freigegeben: "freigegeben", fehler: "Fehler", laeuft: "läuft" };

/** Der Einstieg in Meetings auf der Heute-Seite: nacherzählen (sprechen oder tippen) und die letzten Meetings. */
export function MeetingKarte({ schluessel, meetings, quellen, nacherzaehlen, oeffne, mithoeren }: Eigenschaften) {
  const [tippt, setTippt] = useState(false);
  const [text, setText] = useState("");
  const [meldung, setMeldung] = useState("");

  async function sende() {
    setMeldung("");
    try {
      const antwort = await frage<{ id: string }>("/meetings/nacherzaehlen", { methode: "POST", daten: { text }, schluessel });
      oeffne(antwort.id);
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
  }

  return (
    <section className="spalte eng meetings">
      <h2 className="etikett">Meetings</h2>
      {tippt ? (
        <div className="karte">
          <textarea autoFocus value={text} rows={6} maxLength={20000} aria-label="Bericht über das Meeting"
            placeholder="Was wurde besprochen? Was ist entschieden, wer erledigt was bis wann?" onChange={(e) => setText(e.target.value)} />
          {meldung && <p className="fehler" role="alert">{meldung}</p>}
          <div className="knopfreihe zwei">
            <button type="button" onClick={() => setTippt(false)}>Abbrechen</button>
            <button className="haupt klein" type="button" disabled={!text.trim()} onClick={() => void sende()}>Sortieren</button>
          </div>
        </div>
      ) : (
        <div className="meetingwege">
          {quellen.includes("vor_ort") && (
            <button className="sprechkarte hoert" type="button" onClick={() => mithoeren("vor_ort")}>
              <span className="mikro" aria-hidden="true">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#1A0D05" strokeWidth="2" strokeLinecap="round">
                  <path d="M4 10v4M8 7v10M12 4v16M16 7v10M20 10v4" />
                </svg>
              </span>
              <span><strong>Meeting mithören</strong><span className="leise">Handy auf den Tisch. Ich schreibe mit und sage nichts.</span></span>
            </button>
          )}
          {quellen.includes("rechner") && (
            <button className="sprechkarte hoert" type="button" disabled={!kannRechnerTon()} onClick={() => mithoeren("rechner")}>
              <span className="mikro" aria-hidden="true">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#1A0D05" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <rect x="3" y="4" width="18" height="12" rx="2" /><path d="M8 20h8M12 16v4" />
                </svg>
              </span>
              <span><strong>Online-Meeting mithören</strong><span className="leise">{kannRechnerTon()
                ? "Teams, Zoom oder Meet im Browser. Du teilst den Ton, ich schreibe mit."
                : "Geht am Rechner in Chrome oder Edge, nicht auf diesem Gerät."}</span></span>
            </button>
          )}
          <button className="sprechkarte" type="button" onClick={nacherzaehlen}>
            <span className="mikro" aria-hidden="true">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <rect x="9" y="3" width="6" height="11" rx="3" /><path d="M5 11a7 7 0 0 0 14 0" /><path d="M12 18v3" />
              </svg>
            </span>
            <span><strong>Meeting nacherzählen</strong><span className="leise">Erzähl mir, was besprochen wurde. Ich sortiere es.</span></span>
          </button>
          <button className="schlicht mittig" type="button" onClick={() => setTippt(true)}>Lieber tippen</button>
        </div>
      )}
      {meetings.length > 0 && (
        <div className="karte liste">
          {meetings.slice(0, 4).map((m) => (
            <button className="zeile zeilenknopf" type="button" key={m.id} onClick={() => oeffne(m.id)}>
              <span>{m.titel || "Meeting"}</span>
              <span className={`leise knapp ${m.status === "bereit" ? "gold" : ""}`}>{m.status === "wird_sortiert" && !m.schritt ? "unterbrochen" : STATUS[m.status] ?? m.status} · {vorWann(m.erstellt_am)}</span>
            </button>
          ))}
        </div>
      )}
    </section>
  );
}
