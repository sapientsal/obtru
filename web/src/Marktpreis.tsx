import { useCallback, useEffect, useState } from "react";

import { frage } from "./server";
import { vorKurzem } from "./texte";

export type Gruppe = { marke: string; modell: string; jahr?: number | null; stueck: number; km?: number | null; listenpreis?: number | null;
  anzahl: number; von?: number | null; bis?: number | null; mitte?: number | null; abstand?: number | null; urteil: string;
  quellen?: { url: string; titel: string }[] };
type Vergleich = { status?: "laeuft" | "fertig" | "fehler"; ergebnis?: { gruppen?: Gruppe[]; hinweis?: string; satz?: string; gesamt?: number }; fehler?: string;
  fertig_am?: string | null };

const euro = (zahl?: number | null) => (zahl == null ? "–" : `${zahl.toLocaleString("de-DE", { maximumFractionDigits: 0 })} €`);

/** „26 % unter Markt“, „3 % über Markt“ oder „–“. */
export function abstandText(abstand?: number | null): string {
  if (abstand == null) return "–";
  if (abstand === 0) return "wie der Markt";
  return `${Math.abs(abstand)} % ${abstand < 0 ? "unter" : "über"} Markt`;
}

/** Grün, wenn der Lieferant günstig ist, rot, wenn er über dem Markt liegt. */
export function abstandFarbe(abstand?: number | null): string {
  if (abstand == null) return "leise";
  return abstand <= -5 ? "gut" : abstand >= 5 ? "warn" : "";
}

/** Marktpreise einer Liste: anstoßen, warten, Ergebnis je Modell. */
export function Marktpreis({ listeId, schluessel }: { listeId: string; schluessel: string }) {
  const [stand, setStand] = useState<Vergleich | null>(null);
  const [fehler, setFehler] = useState("");
  const lade = useCallback(() => frage<Vergleich>(`/angebote/${listeId}/marktpreise`, { schluessel }).then(setStand, () => undefined), [listeId, schluessel]);

  useEffect(() => { void lade(); }, [lade]);
  useEffect(() => {
    if (stand?.status !== "laeuft") return;
    const takt = window.setInterval(() => void lade(), 5000);
    return () => window.clearInterval(takt);
  }, [stand?.status, lade]);

  const starte = async () => {
    setFehler("");
    try {
      await frage(`/angebote/${listeId}/marktpreise`, { methode: "POST", schluessel });
      setStand({ status: "laeuft" });
    } catch (e) {
      setFehler(e instanceof Error ? e.message : "Das hat nicht geklappt.");
    }
  };

  const gruppen = stand?.ergebnis?.gruppen ?? [];
  return (
    <div className="spalte">
      {stand?.status === "laeuft" && <span className="leise" role="status">Ich vergleiche die Preise mit Inseraten im Internet. Das dauert ein paar Minuten.
        {stand.ergebnis?.gesamt ? ` Bisher ${gruppen.length} von ${stand.ergebnis.gesamt} Modellen geprüft.` : ""}</span>}
      {stand?.status === "fehler" && <span className="fehler">Der Vergleich hat nicht geklappt: {stand.fehler}</span>}
      {stand?.ergebnis?.satz && <span><strong>{stand.ergebnis.satz}</strong>{stand.fertig_am ? <span className="leise"> · {vorKurzem(stand.fertig_am)}</span> : null}</span>}
      {gruppen.length > 0 && (
        <div className="tabelle">
          <table>
            <thead><tr><th>Modell</th><th>Liste</th><th>Markt</th><th>Abstand</th><th>Quellen</th></tr></thead>
            <tbody>{gruppen.map((g, i) => (
              <tr key={i}>
                <td>{g.marke} {g.modell}{g.jahr ? ` · ${g.jahr}` : ""}<br /><span className="leise">{g.stueck} Stück{g.km ? ` · ${g.km.toLocaleString("de-DE")} km` : ""}</span></td>
                <td>{euro(g.listenpreis)}</td>
                <td>{g.mitte == null ? <span className="leise">{g.urteil}</span> : <>{euro(g.mitte)}<br /><span className="leise">{euro(g.von)}–{euro(g.bis)} · {g.anzahl} Inserate</span></>}</td>
                <td className={abstandFarbe(g.abstand)}>{abstandText(g.abstand)}</td>
                <td>{(g.quellen ?? []).slice(0, 2).map((q) => <a key={q.url} href={q.url} target="_blank" rel="noreferrer noopener">{q.titel || new URL(q.url).hostname}<br /></a>)}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      )}
      {stand?.ergebnis?.hinweis && <span className="leise">{stand.ergebnis.hinweis}</span>}
      {fehler && <span className="fehler">{fehler}</span>}
      {stand?.status !== "laeuft" && <span className="knopfzeile">
        <button className="schlicht links" type="button" onClick={() => void starte()}>{stand?.status ? "NEU VERGLEICHEN" : "MIT DEM MARKT VERGLEICHEN"}</button></span>}
    </div>
  );
}
