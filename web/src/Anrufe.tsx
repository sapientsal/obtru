import { useEffect, useState } from "react";

import { AnrufeTeam } from "./AnrufeTeam";
import { dauerText } from "./Mithoeren";
import { frage } from "./server";
import { vorWann } from "./texte";
import { kannRechnerTon } from "./ton";

export type AnrufKurz = {
  id: string; titel: string; status: string; dauer_sekunden: number; erstellt_am: string;
  auswertung: { stand: string; gesamt: number | null; kunde: string; ergebnis: string } | null;
};
type Eigenschaften = { schluessel: string; zurueck: () => void; oeffne: (id: string) => void; aufnehmen: (quelle: "anruf" | "anruf_rechner") => void };

export const ERGEBNIS: Record<string, string> = {
  termin: "Termin steht", angebot: "Angebot zugesagt", abschluss: "Abschluss", rueckruf: "Rückruf", kein_interesse: "kein Interesse", offen: "offen",
};

/** Was in der Liste neben einem Anruf steht: der Stand der Auswertung in Worten. */
export function standText(anruf: AnrufKurz): string {
  const stand = anruf.auswertung?.stand;
  if (anruf.status === "laeuft") return "wird aufgenommen";
  if (stand === "fertig") return `${anruf.auswertung?.gesamt ? `${anruf.auswertung.gesamt} von 10 · ` : ""}${ERGEBNIS[anruf.auswertung?.ergebnis ?? ""] ?? "ausgewertet"}`;
  if (stand === "zu_kurz") return "zu kurz für eine Auswertung";
  if (stand === "fehler" || anruf.status === "fehler") return "Auswertung gescheitert";
  return "wird ausgewertet";
}

/** Die Seite „Anrufe“: Aufnahme starten und die eigenen Anrufe mit ihrer Auswertung. Niemand sonst sieht sie. */
export function Anrufe({ schluessel, zurueck, oeffne, aufnehmen }: Eigenschaften) {
  const [stand, setStand] = useState<{ erlaubt: boolean; leitung?: boolean; anrufe: AnrufKurz[] } | null>(null);
  const [team, setTeam] = useState(false);
  useEffect(() => {
    const lade = () => frage<{ erlaubt: boolean; leitung?: boolean; anrufe: AnrufKurz[] }>("/anrufe", { schluessel }).then(setStand, () => undefined);
    void lade();
    const takt = window.setInterval(lade, 8000);
    return () => window.clearInterval(takt);
  }, [schluessel]);
  const rechner = kannRechnerTon();
  if (team) return <AnrufeTeam schluessel={schluessel} zurueck={() => setTeam(false)} />;
  return (
    <main className="seite mitleiste">
      <div className="kopfzeile nurhandy"><span className="etikett">Anrufe</span><button className="schlicht" type="button" onClick={zurueck}>Zurück</button></div>
      <h1 className="links">Anrufe</h1>
      <section className="spalte eng meetings">
        <p className="leise breit">Nimm ein Kundengespräch auf und sieh danach, was gut lief, was besser geht, was für ein Kunde das war und was daraus folgt. Mitschrift und Auswertung siehst nur du. Deine Leitung sieht daraus nur Zahlen und Schwerpunkte: Noten, Redeanteil, Ergebnisse und ob Folgeaufgaben erledigt sind.</p>
        {stand?.leitung && <button className="haupt klein" type="button" onClick={() => setTeam(true)}>Anrufe im Team ansehen</button>}
        {stand && !stand.erlaubt ? <p className="karte leise">Das Aufnehmen von Anrufen ist für deine Firma ausgeschaltet. Die Leitung schaltet es unter Mehr, Anbindungen ein.</p> : (
          <div className="meetingwege">
            <button className="sprechkarte hoert" type="button" onClick={() => aufnehmen("anruf")}>
              <span className="mikro" aria-hidden="true">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#1A0D05" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2" />
                </svg>
              </span>
              <span><strong>Anruf aufnehmen</strong><span className="leise">Telefon auf Lautsprecher, neben dieses Gerät gelegt.</span></span>
            </button>
            <button className="sprechkarte hoert" type="button" disabled={!rechner} onClick={() => aufnehmen("anruf_rechner")}>
              <span className="mikro" aria-hidden="true">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#1A0D05" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <rect x="3" y="4" width="18" height="12" rx="2" /><path d="M8 20h8M12 16v4" />
                </svg>
              </span>
              <span><strong>Anruf über die Telefonanlage im Browser</strong><span className="leise">{rechner
                ? "Aircall, CloudTalk oder eine andere Anlage im Tab. Du teilst den Ton."
                : "Geht am Rechner in Chrome oder Edge, nicht auf diesem Gerät."}</span></span>
            </button>
          </div>
        )}
        {stand && stand.anrufe.length > 0 && (
          <div className="karte liste">
            {stand.anrufe.map((anruf) => (
              <button className="zeile zeilenknopf hoch" type="button" key={anruf.id} onClick={() => oeffne(anruf.id)}>
                <span>{anruf.auswertung?.kunde || anruf.titel || "Anruf"}<span className="leise knapp block">{vorWann(anruf.erstellt_am)} · {dauerText(anruf.dauer_sekunden)}</span></span>
                <span className={`leise knapp ${anruf.auswertung?.stand === "fertig" ? "gold" : ""}`}>{standText(anruf)}</span>
              </button>
            ))}
          </div>
        )}
        {stand && stand.anrufe.length === 0 && stand.erlaubt && <p className="leise breit">Noch kein Anruf aufgenommen.</p>}
      </section>
    </main>
  );
}
