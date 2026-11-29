import { useCallback, useEffect, useState } from "react";

import { frage } from "./server";
import { vorWann } from "./texte";

type Gespraech = { id: string; art: string; titel: string; zusammenfassung: string; beginn: string; beitraege: number; auszug: string };
type Wortlaut = { eintraege: { wer: string; text: string }[] };

const ART: Record<string, string> = { gespraech: "Gespräch", kennenlernen: "Kennenlernen", meeting: "Meeting" };

/** Der Auszug einer Fundstelle: «…» markiert die Treffer, wir machen daraus Teile zum Hervorheben. */
export function teileAuszug(auszug: string): { text: string; treffer: boolean }[] {
  return auszug.split(/(«[^»]*»)/).filter(Boolean).map((teil) =>
    teil.startsWith("«") ? { text: teil.slice(1, -1), treffer: true } : { text: teil, treffer: false });
}

/** Frühere Gespräche und Meetings: durchsuchen, nachlesen, löschen. */
export function Archiv({ schluessel }: { schluessel: string }) {
  const [suche, setSuche] = useState("");
  const [liste, setListe] = useState<Gespraech[] | null>(null);
  const [tage, setTage] = useState(365);
  const [offen, setOffen] = useState<{ id: string; wortlaut: Wortlaut } | null>(null);
  const [sicher, setSicher] = useState(false);
  const [meldung, setMeldung] = useState("");

  const lade = useCallback((text: string) => {
    frage<{ gespraeche: Gespraech[]; aufheben_tage: number }>(`/archiv?suche=${encodeURIComponent(text)}`, { schluessel })
      .then((stand) => { setListe(stand.gespraeche); setTage(stand.aufheben_tage); }, (grund: Error) => setMeldung(grund.message));
  }, [schluessel]);
  useEffect(() => {
    const warte = window.setTimeout(() => lade(suche), suche ? 300 : 0);
    return () => window.clearTimeout(warte);
  }, [suche, lade]);

  async function oeffne(id: string) {
    if (offen?.id === id) return setOffen(null);
    setOffen({ id, wortlaut: await frage<Wortlaut>(`/archiv/${id}`, { schluessel }) });
  }
  async function loesche(pfad: string, text: string) {
    await frage(pfad, { methode: "DELETE", schluessel }).catch(() => undefined);
    setOffen(null);
    setSicher(false);
    setMeldung(text);
    lade(suche);
  }

  return (
    <section className="spalte eng archiv">
      <input type="search" value={suche} placeholder="In früheren Gesprächen suchen, etwa „Tim Preisliste“"
        aria-label="In früheren Gesprächen suchen" onChange={(e) => setSuche(e.target.value)} />
      <p className="leise">Du kannst auch einfach fragen: „Was hab ich letzte Woche zu Tim gesagt?“ Der Wortlaut bleibt {Math.round(tage / 30)} Monate,
        was wichtig war, steht dann längst im Gedächtnis.</p>
      {meldung && <p className="leise" role="status">{meldung}</p>}
      {liste && liste.length === 0 && <p className="leer">{suche ? "Dazu finde ich nichts." : "Noch keine Gespräche im Archiv."}</p>}
      {liste?.map((g) => (
        <div className="karte archivkarte" key={g.id}>
          <button className="archivkopf" type="button" aria-expanded={offen?.id === g.id} onClick={() => void oeffne(g.id)}>
            <span className="bereichsname">{ART[g.art] ?? g.art} · {vorWann(g.beginn)}</span>
            <strong>{g.titel || "Ohne Titel"}</strong>
            {g.auszug ? <span className="leise">{teileAuszug(g.auszug).map((t, i) => t.treffer ? <mark key={i}>{t.text}</mark> : t.text)}</span>
              : g.zusammenfassung && <span className="leise">{g.zusammenfassung}</span>}
          </button>
          {offen?.id === g.id && (
            <div className="wortlaut">
              {offen.wortlaut.eintraege.map((e, i) => <p key={i}><b>{e.wer}:</b> {e.text}</p>)}
              <button className="schlicht" type="button" onClick={() => void loesche(`/archiv/${g.id}`, "Gespräch gelöscht.")}>Dieses Gespräch löschen</button>
            </div>
          )}
        </div>
      ))}
      {liste && liste.length > 0 && !suche && (
        <button className={sicher ? "gefahr" : "schlicht"} type="button"
          onClick={() => (sicher ? void loesche("/archiv", "Alle Gespräche gelöscht. Das Gedächtnis bleibt.") : setSicher(true))}>
          {sicher ? "Wirklich alle Gespräche löschen?" : "Alle Gespräche löschen"}</button>
      )}
    </section>
  );
}
