import { useCallback, useEffect, useState } from "react";

import { frage } from "./server";

type Fall = { nr: number; name: string; kategorie: string; frage: string; erwartet: string; antwort: string; richtig: boolean; grund: string; gedaechtnis?: string[] };
type Ergebnis = {
  bestanden: number; anzahl: number; kosten_mikro: number; am?: string; fehler?: string;
  je_kategorie: Record<string, { name: string; bestanden: number; anzahl: number }>; faelle: Fall[];
};
type Stand = { laeuft: boolean; ergebnis: Ergebnis | null; faelle: number };

/** Das Ergebnis in einem Satz, etwa „10 von 12 richtig, 0,31 $“. */
export function ergebnisSatz(e: Pick<Ergebnis, "bestanden" | "anzahl" | "kosten_mikro">): string {
  return `${e.bestanden} von ${e.anzahl} richtig, ${(e.kosten_mikro / 1_000_000).toFixed(2).replace(".", ",")} $`;
}

type Eigenschaften = { schluessel: string; art?: "gedaechtnis" | "sprache" | "browser" };
const ARTEN = {
  gedaechtnis: { weg: "/gedaechtnis/pruefsatz", titel: "Prüfsatz: wie gut erinnert sich Obtru?",
    text: "feste Fragen mit erwarteter Antwort. Obtru lernt aus Beispielgesprächen und wird dann gefragt. Dein eigenes Gedächtnis bleibt unberührt." },
  sprache: { weg: "/sprache/pruefsatz", titel: "Prüfsatz: reagiert Obtru im Gespräch richtig?",
    text: "Sätze aus echten Gesprächen, jeder mit der Reaktion, die richtig wäre. Es wird nichts ausgeführt oder gesendet." },
  browser: { weg: "/erweiterung/pruefsatz", titel: "Prüfsatz: wählt der Browser-Agent den richtigen Schritt?",
    text: "feste Lagen auf Websites, jede mit dem Schritt, der richtig wäre. Es wird nichts geöffnet und nichts angeklickt." },
};

/** Ein Prüfsatz (Gedächtnis oder Gespräch): feste Fälle mit erwarteter Reaktion. Zeigt, ob Obtru nach einem Umbau besser oder schlechter ist. */
export function Pruefsatz({ schluessel, art = "gedaechtnis" }: Eigenschaften) {
  const { weg, titel, text } = ARTEN[art];
  const [stand, setStand] = useState<Stand | null>(null);
  const [meldung, setMeldung] = useState("");
  const lade = useCallback(() => frage<Stand>(`${weg}/stand`, { schluessel }).then(setStand, () => undefined), [schluessel, weg]);
  useEffect(() => { void lade(); }, [lade]);
  useEffect(() => {
    if (!stand?.laeuft) return;
    const takt = window.setInterval(() => void lade(), 4000);
    return () => window.clearInterval(takt);
  }, [stand?.laeuft, lade]);

  async function starte() {
    setMeldung("");
    try {
      setStand({ ...(await frage<Stand>(weg, { methode: "POST", schluessel })), faelle: stand?.faelle ?? 0 });
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
  }

  if (!stand) return null;
  const e = stand.ergebnis;
  return (
    <details className="frueher">
      <summary>{titel}</summary>
      <div className="spalte eng">
        <span className="leise">{stand.faelle} {text} Ein Lauf dauert ein, zwei Minuten und kostet unter 50 Cent aus dem Kontingent der Firma.</span>
        <button type="button" disabled={stand.laeuft} onClick={() => void starte()}>{stand.laeuft ? "Läuft …" : "Prüfsatz starten"}</button>
        {meldung && <span className="fehler" role="alert">{meldung}</span>}
        {e?.fehler && <span className="fehler">{e.fehler}</span>}
        {e && !e.fehler && (
          <>
            <strong>{ergebnisSatz(e)}</strong>
            <span className="leise">{Object.values(e.je_kategorie).map((k) => `${k.name}: ${k.bestanden}/${k.anzahl}`).join(" · ")}</span>
            {e.faelle.filter((f) => !f.richtig).map((f) => (
              <div className="frueherzeile" key={f.nr}>
                <span><strong>Falsch: {f.name}</strong></span>
                <span>Frage: {f.frage}</span>
                <span>Erwartet: {f.erwartet}</span>
                <span>Obtru: {f.antwort || "(keine Antwort)"}</span>
                <span className="leise">{f.grund}{(f.gedaechtnis ?? []).length > 0 && ` · Gemerkt hatte er: ${f.gedaechtnis!.join(" | ")}`}</span>
              </div>
            ))}
          </>
        )}
      </div>
    </details>
  );
}
