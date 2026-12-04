import { useCallback, useEffect, useState } from "react";

import { frage } from "./server";

type Eintrag = { wort: string; gesagt: string; quelle: "ki" | "person"; gehoert: string };
type Ergebnis = { modell: string; mittel: number; saetze: { satz: string; gesprochen: string; gehoert: string; treffer: number; fehlt: string[] }[] };

/** Woher eine Aussprache kommt, in Worten. */
export function herkunft(eintrag: Pick<Eintrag, "quelle" | "gesagt" | "wort">): string {
  if (eintrag.quelle === "person") return "so gewünscht";
  return eintrag.gesagt === eintrag.wort ? "geprüft, passt so" : "selbst gelernt, geprüft";
}

/** Wie Obtru schwierige Wörter sagt. Lernt sich von selbst; hier nur zum Nachsehen und Löschen. */
export function Aussprache({ schluessel }: { schluessel: string }) {
  const [eintraege, setEintraege] = useState<Eintrag[]>([]);
  const lade = useCallback(() => { frage<Eintrag[]>("/sprache/aussprache", { schluessel }).then(setEintraege, () => undefined); }, [schluessel]);
  useEffect(lade, [lade]);
  if (eintraege.length === 0) return null;
  return (
    <details className="spalte eng">
      <summary className="etikett">WIE ICH WÖRTER AUSSPRECHE · {eintraege.length}</summary>
      <span className="leise">Das lerne ich selbst und prüfe es durch Zurückhören. Sag mir im Gespräch, wenn ich ein Wort falsch sage.</span>
      <div className="karte liste">
        {eintraege.map((e) => (
          <div className="zeile" key={e.wort}>
            <span><strong>{e.wort}</strong>{e.gesagt !== e.wort && <> → „{e.gesagt}“</>} <span className="leise">· {herkunft(e)}</span></span>
            <button className="schlicht" type="button" aria-label={`${e.wort} vergessen`} onClick={() => {
              frage(`/sprache/aussprache/${encodeURIComponent(e.wort)}`, { methode: "DELETE", schluessel }).then(lade, () => undefined);
            }}>✕</button>
          </div>
        ))}
      </div>
    </details>
  );
}

/** Der Hörtest: Obtru spricht schwierige Sätze, ein neutraler Zuhörer schreibt mit. Für den Vergleich der Stimmenmodelle. */
export function Hoertest({ schluessel }: { schluessel: string }) {
  const [ergebnis, setErgebnis] = useState<Ergebnis | null>(null);
  const [laeuft, setLaeuft] = useState("");
  const [meldung, setMeldung] = useState("");
  const starte = (modell: string) => {
    setLaeuft(modell);
    setMeldung("");
    frage<Ergebnis>("/sprache/hoertest", { methode: "POST", daten: { modell }, schluessel })
      .then(setErgebnis, (grund: Error) => setMeldung(grund.message)).finally(() => setLaeuft(""));
  };
  return (
    <div className="spalte eng">
      <div className="knopfreihe zwei">
        <button type="button" disabled={Boolean(laeuft)} onClick={() => starte("eleven_flash_v2_5")}>{laeuft === "eleven_flash_v2_5" ? "Teste …" : "Hörtest Flash"}</button>
        <button type="button" disabled={Boolean(laeuft)} onClick={() => starte("eleven_v4_turbo")}>{laeuft === "eleven_v4_turbo" ? "Teste …" : "Hörtest v4 Turbo"}</button>
      </div>
      {meldung && <span className="fehler">{meldung}</span>}
      {ergebnis && (
        <div className="karte liste">
          <div className="zeile"><strong>{ergebnis.modell}</strong><strong>{ergebnis.mittel} %</strong></div>
          {ergebnis.saetze.map((s) => (
            <div className="zeile spalte-zeile" key={s.satz}>
              <span>{s.satz} <span className="leise">· {s.treffer} %</span></span>
              <span className="leise">gehört: {s.gehoert}</span>
              {s.fehlt.length > 0 && <span className="fehler">nicht angekommen: {s.fehlt.join(", ")}</span>}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
