import { useCallback, useEffect, useState } from "react";

import { sek } from "./Messwerte";
import { frage } from "./server";
import { uhrzeit } from "./texte";

type Schritte = { ende_erkennen?: number | null; denken?: number | null; stimme?: number | null; antwortzeit?: number | null };
type Ergebnis = {
  nr: number; text: string; erwartet: string; gehoert: string; antwort: string;
  verstanden: number; schritte: Schritte; fehler: string;
};
type Lauf = {
  id: string; erstellt_am: string; status: string; geplant: number; ergebnisse: Ergebnis[];
  einstellungen: { kopf?: string; laufend?: boolean; voreilig?: boolean; schwelleEnde?: number; schwelleFrueh?: number };
  zusammenfassung: { anzahl: number; gemessen: number; mitte: number | null; langsamste: number | null; im_ziel: number; verstanden: number | null; fehler: number };
};

const ART: Record<string, string> = { beantworten: "beantworten", nicht_wissen: "nicht wissen", vorbereiten: "vorbereiten", nachfragen: "nachfragen" };
const prozent = (wert: number | null) => (wert === null ? "–" : `${Math.round(wert * 100)} %`);

function einstellung(lauf: Lauf): string {
  const e = lauf.einstellungen;
  return [
    e.kopf ?? "claude", e.laufend === false ? "Stimme satzweise" : "Stimme laufend",
    `Ende ${e.schwelleEnde ?? 0.7}`, e.voreilig === false ? "ohne Vorbereiten" : `früh ab ${e.schwelleFrueh ?? 0.4}`,
  ].join(" · ").replace(/\./g, ",");
}

/** Lässt alle eingesprochenen Sätze durchlaufen und zeigt Zeiten und Antworten. */
export function Testlaeufe({ schluessel, eingesprochen, gesperrt }: { schluessel: string; eingesprochen: number; gesperrt: boolean }) {
  const [laeufe, setLaeufe] = useState<Lauf[]>([]);
  const [offen, setOffen] = useState("");
  const [meldung, setMeldung] = useState("");

  const lade = useCallback(() => {
    frage<Lauf[]>("/sprache/testlaeufe", { schluessel }).then(setLaeufe, () => undefined);
  }, [schluessel]);

  const laeuft = laeufe.some((lauf) => lauf.status === "laeuft");
  useEffect(lade, [lade]);
  useEffect(() => {
    if (!laeuft) return;
    const takt = window.setInterval(lade, 2000);
    return () => window.clearInterval(takt);
  }, [laeuft, lade]);

  async function starte() {
    setMeldung("");
    try {
      const antwort = await frage<{ id: string }>("/sprache/testlaeufe", { methode: "POST", schluessel });
      setOffen(antwort.id);
      lade();
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
  }

  return (
    <section className="spalte">
      <h2 className="etikett">TEST MIT DEN EINGESPROCHENEN SÄTZEN</h2>
      <button className="haupt" type="button" disabled={eingesprochen === 0 || laeuft || gesperrt} onClick={() => void starte()}>
        {laeuft ? "Test läuft …" : `Test laufen lassen (${eingesprochen} Sätze)`}
      </button>
      <p className="leise">Nimmt die Einstellungen aus dem Sprach-Test (Stimme, Regler). Dauert etwa acht Sekunden je Satz.</p>
      {meldung && <p className="fehler" role="alert">{meldung}</p>}
      {laeufe.map((lauf) => {
        const z = lauf.zusammenfassung;
        const gut = lauf.status === "fertig" && z.im_ziel >= Math.ceil(z.anzahl * 0.9) && z.fehler === 0;
        return (
          <div className="karte" key={lauf.id}>
            <div className="kartenkopf">
              <span>{z.im_ziel} von {lauf.status === "laeuft" ? lauf.geplant : z.anzahl} unter 1 s</span>
              <span className={`marke ${lauf.status === "laeuft" ? "" : gut ? "gut" : "schlecht"}`}>
                {lauf.status === "laeuft" ? `${z.anzahl}/${lauf.geplant}` : lauf.status === "fertig" ? sek(z.mitte) : "abgebrochen"}
              </span>
            </div>
            <span className="leise">{uhrzeit(lauf.erstellt_am)} · {einstellung(lauf)}</span>
            <dl className="werte">
              <dt>Antwortzeit (Mitte)</dt><dd>{sek(z.mitte)}</dd>
              <dt>Langsamste</dt><dd>{sek(z.langsamste)}</dd>
              <dt>Richtig verstanden</dt><dd>{prozent(z.verstanden)}</dd>
              {z.fehler > 0 && <><dt>Ohne Antwort</dt><dd className="erreicht">{z.fehler}</dd></>}
            </dl>
            <button type="button" onClick={() => setOffen(offen === lauf.id ? "" : lauf.id)}>
              {offen === lauf.id ? "Sätze ausblenden" : "Sätze und Antworten zeigen"}
            </button>
            {offen === lauf.id && lauf.ergebnisse.map((e) => (
              <div className="stimme" key={e.nr}>
                <div className="kartenkopf">
                  <span>{e.nr}. {e.text}</span>
                  <span className={`marke ${(e.schritte.antwortzeit ?? 9) < 1 ? "gut" : "schlecht"}`}>{sek(e.schritte.antwortzeit ?? null)}</span>
                </div>
                {e.verstanden < 0.9 && <span className="fehler">Gehört: „{e.gehoert || "nichts"}“</span>}
                <span>{e.fehler || e.antwort}</span>
                <span className="leise">
                  Erwartet: {ART[e.erwartet]} · Ende {sek(e.schritte.ende_erkennen ?? null)} · Denken {sek(e.schritte.denken ?? null)} · Stimme {sek(e.schritte.stimme ?? null)}
                </span>
              </div>
            ))}
          </div>
        );
      })}
    </section>
  );
}
