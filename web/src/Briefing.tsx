import { useCallback, useEffect, useState } from "react";

import { frage } from "./server";
import { uhrzeit } from "./texte";

type Punkt = { bereich: string; text: string; ziel?: string; handeln?: boolean };
export type Briefing = {
  id: string; stichtag: string; kopfzeile: string; text: string; punkte: Punkt[]; quelle: "ki" | "vorlage";
  erstellt_am: string; gehoert_am: string | null;
};

/** Was das Briefing vorliest, wenn man auf „Vorlesen“ tippt. Der Gesprächskopf kennt das Briefing und trägt es vor. */
export const VORLESEN = "Lies mir mein Briefing vor.";
const ZEILEN_HOECHSTENS = 5;

/** Wie lange das Vorlesen ungefähr dauert, etwa „ca. 30 Sek.“ (gut zweieinhalb Wörter je Sekunde). */
export function dauerText(text: string): string {
  const sekunden = Math.max(10, Math.round(text.split(/\s+/).filter(Boolean).length / 2.6 / 5) * 5);
  return sekunden < 60 ? `ca. ${sekunden} Sek.` : `ca. ${Math.round(sekunden / 60)} Min.`;
}

/** Erst was zu tun ist, dann was gut zu wissen ist; innerhalb davon in der Reihenfolge des Briefings. */
export function ordne(punkte: Punkt[]): { tun: Punkt[]; wissen: Punkt[] } {
  return { tun: punkte.filter((p) => p.handeln !== false), wissen: punkte.filter((p) => p.handeln === false) };
}

/** Rückfragen zum Gedächtnis sind Verwaltung: Sie stehen nicht vorn, sondern hinter „weitere“. */
export function vorn(punkte: Punkt[], hoechstens = ZEILEN_HOECHSTENS): Punkt[] {
  const { tun, wissen } = ordne(punkte.filter((p) => p.bereich !== "Gedächtnis"));
  return [...tun, ...wissen].slice(0, hoechstens);
}

type Eigenschaften = { schluessel: string; vorlesen: (frage: string) => void; gehe: (ziel: string) => void; ersatz: string };

/** Oben auf der Übersicht: das Briefing des Tages. Eine Kopfzeile, darunter die Punkte zum Antippen; der Text ist zum Vorlesen da. */
export function BriefingKarte({ schluessel, vorlesen, gehe, ersatz }: Eigenschaften) {
  const [briefing, setBriefing] = useState<Briefing | null>(null);
  const [alle, setAlle] = useState(false);
  const [text, setText] = useState(false);
  const [schreibt, setSchreibt] = useState(false);
  const [meldung, setMeldung] = useState("");

  useEffect(() => { frage<Briefing>("/briefing", { schluessel }).then(setBriefing, () => undefined); }, [schluessel]);
  const gehoert = useCallback(() => {
    setBriefing((alt) => (alt && !alt.gehoert_am ? { ...alt, gehoert_am: new Date().toISOString() } : alt));
    void frage("/briefing/gehoert", { methode: "POST", schluessel }).catch(() => undefined);
  }, [schluessel]);

  // Solange das Briefing noch entsteht, steht die Kurzlage aus den Zahlen da.
  if (!briefing) return <p className="kurzlage">{ersatz}</p>;
  const neu = !briefing.gehoert_am;
  const { tun, wissen } = ordne(briefing.punkte);
  const sichtbar = alle ? [...tun, ...wissen] : vorn(briefing.punkte);
  const mehr = tun.length + wissen.length - sichtbar.length;

  return (
    <section className={`karte briefing${neu ? " neu" : ""}`} aria-label="Dein Briefing">
      <div className="briefingkopf">
        <span className="bereichsname gold">Dein Briefing · {uhrzeit(briefing.erstellt_am)}</span>
        <button className="schlicht" type="button" disabled={schreibt} onClick={() => {
          setSchreibt(true);
          setMeldung("");
          frage<Briefing>("/briefing/neu", { methode: "POST", schluessel }).then(setBriefing, (grund: Error) => setMeldung(grund.message))
            .finally(() => setSchreibt(false));
        }}>{schreibt ? "Schreibe …" : "Neu"}</button>
      </div>
      <h2 className="briefingkopfzeile">{briefing.kopfzeile || briefing.text.split(". ")[0]}</h2>
      <button className={`vorlesen${neu ? " neu" : ""}`} type="button" onClick={() => { gehoert(); vorlesen(VORLESEN); }}>
        <span className="spielen" aria-hidden="true">▶</span>
        <span><strong>Vorlesen</strong><span className="leise">{dauerText(briefing.text)}</span></span>
      </button>
      {sichtbar.length > 0 && (
        <ul className="briefingzeilen">
          {sichtbar.map((p, nr) => (
            <li key={nr}>
              <button type="button" className={p.handeln === false ? "wissen" : "tun"} onClick={() => { gehoert(); gehe(p.ziel ?? "heute"); }}>
                <span className="bereichsname">{p.bereich}</span>
                <span className="zeilentext">{p.text}</span>
                <span className="pfeil" aria-hidden="true">›</span>
              </button>
            </li>
          ))}
        </ul>
      )}
      <div className="knopfzeile">
        {mehr > 0 && <button className="schlicht" type="button" onClick={() => setAlle(true)}>{mehr} weitere</button>}
        <button className="schlicht" type="button" onClick={() => { setText(!text); gehoert(); }}>{text ? "Text ausblenden" : "Als Text lesen"}</button>
        {neu && <button className="schlicht" type="button" onClick={gehoert}>Erledigt</button>}
      </div>
      {text && <p className="briefingtext">{briefing.text}</p>}
      {meldung && <span className="fehler" role="status">{meldung}</span>}
    </section>
  );
}
