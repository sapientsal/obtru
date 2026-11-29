import { useCallback, useEffect, useState } from "react";

import { frage } from "./server";
import { uhrzeit } from "./texte";

export type Briefing = {
  id: string; stichtag: string; text: string; punkte: { bereich: string; text: string }[]; quelle: "ki" | "vorlage";
  erstellt_am: string; gehoert_am: string | null;
};

/** Was das Briefing vorliest, wenn man auf „Vorlesen“ tippt. Der Gesprächskopf kennt das Briefing und trägt es vor. */
export const VORLESEN = "Lies mir mein Briefing vor.";

/** Die Punkte nach Bereichen, in der Reihenfolge, in der sie kamen. */
export function nachBereichen(punkte: Briefing["punkte"]): [string, string[]][] {
  const gruppen = new Map<string, string[]>();
  for (const punkt of punkte) gruppen.set(punkt.bereich, [...(gruppen.get(punkt.bereich) ?? []), punkt.text]);
  return [...gruppen.entries()];
}

type Eigenschaften = { schluessel: string; vorlesen: (frage: string) => void; ersatz: string };

/** Oben auf der Übersicht: das Briefing des Tages. Ungehört groß mit „Vorlesen“, danach ruhig und kürzer. */
export function BriefingKarte({ schluessel, vorlesen, ersatz }: Eigenschaften) {
  const [briefing, setBriefing] = useState<Briefing | null>(null);
  const [offen, setOffen] = useState(false);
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
  const gruppen = nachBereichen(briefing.punkte);

  return (
    <section className={`karte briefing${neu ? " neu" : ""}`} aria-label="Dein Briefing">
      <div className="briefingkopf">
        <span className="bereichsname gold">Dein Briefing · {uhrzeit(briefing.erstellt_am)}</span>
        <button className="schlicht" type="button" disabled={schreibt} onClick={() => {
          setSchreibt(true);
          setMeldung("");
          frage<Briefing>("/briefing/neu", { methode: "POST", schluessel }).then(setBriefing, (grund: Error) => setMeldung(grund.message))
            .finally(() => setSchreibt(false));
        }}>{schreibt ? "Schreibe …" : "Neu schreiben"}</button>
      </div>
      <p className={`briefingtext${neu || offen ? "" : " kurz"}`}>{briefing.text}</p>
      {meldung && <span className="fehler" role="status">{meldung}</span>}
      <div className="knopfzeile">
        <button className={neu ? "haupt" : ""} type="button" onClick={() => { gehoert(); vorlesen(VORLESEN); }}>
          <span aria-hidden="true">▶ </span>Vorlesen
        </button>
        {neu && <button type="button" onClick={gehoert}>Gelesen</button>}
        {!neu && !offen && <button className="schlicht" type="button" onClick={() => setOffen(true)}>Ganz lesen</button>}
      </div>
      {gruppen.length > 0 && (neu || offen) && (
        <details className="briefingpunkte">
          <summary>Im Einzelnen</summary>
          {gruppen.map(([bereich, texte]) => (
            <div key={bereich}><span className="bereichsname">{bereich}</span>{texte.map((t) => <p key={t}>{t}</p>)}</div>
          ))}
        </details>
      )}
    </section>
  );
}
