import { useCallback, useEffect, useState } from "react";

import { sek } from "./Messwerte";
import { frage } from "./server";
import { uhrzeit } from "./texte";

type Schritte = { ende_erkennen?: number | null; denken?: number | null; stimme?: number | null; antwortzeit?: number | null };
type Urteil = { reaktion: string; passt: boolean; knapp: boolean; grund: string };
type Ergebnis = {
  nr: number; text: string; erwartet: string; gehoert: string; antwort: string;
  verstanden: number; schritte: Schritte; fehler: string; urteil?: Urteil;
};
type Wahl = { kopf?: string; laufend?: boolean; voreilig?: boolean; schwelleEnde?: number; schwelleFrueh?: number };
type Lauf = {
  id: string; erstellt_am: string; status: string; geplant: number; reihe: string | null;
  ergebnisse: Ergebnis[]; einstellungen: Wahl;
  zusammenfassung: {
    anzahl: number; gemessen: number; mitte: number | null; langsamste: number | null; im_ziel: number;
    verstanden: number | null; fehler: number; abgeschnitten: number; beurteilt: number; passt: number; knapp: number;
  };
};
type Rang = { id: string; brauchbar: boolean; einstellungen: Wahl; mitte: number; im_ziel: number; anzahl: number; abgeschnitten: number; passt: number; beurteilt: number };
type Reihe = { reihe: string; laeufe: number; fertig: number; laeuft: boolean; rangliste: Rang[] };

const ART: Record<string, string> = { beantworten: "beantworten", nicht_wissen: "nicht wissen", vorbereiten: "vorbereiten", nachfragen: "nachfragen" };
const prozent = (wert: number | null) => (wert === null ? "–" : `${Math.round(wert * 100)} %`);
const komma = (zahl: number | undefined, ersatz: number) => String(zahl ?? ersatz).replace(".", ",");
const regler = (e: Wahl) => `Ende ${komma(e.schwelleEnde, 0.7)} · ${e.voreilig === false ? "ohne Vorbereiten" : `früh ab ${komma(e.schwelleFrueh, 0.4)}`}`;
const einstellung = (e: Wahl) => `${e.kopf ?? "claude"} · ${e.laufend === false ? "Stimme satzweise" : "Stimme laufend"} · ${regler(e)}`;

/** Lässt die eingesprochenen Sätze durchlaufen, einzeln oder mit allen Regler-Stellungen. */
export function Testlaeufe({ schluessel, eingesprochen, gesperrt }: { schluessel: string; eingesprochen: number; gesperrt: boolean }) {
  const [laeufe, setLaeufe] = useState<Lauf[]>([]);
  const [reihen, setReihen] = useState<Reihe[]>([]);
  const [offen, setOffen] = useState("");
  const [meldung, setMeldung] = useState("");

  const lade = useCallback(() => {
    frage<{ laeufe: Lauf[]; reihen: Reihe[] }>("/sprache/testlaeufe", { schluessel }).then((antwort) => {
      setLaeufe(antwort.laeufe);
      setReihen(antwort.reihen);
    }, () => undefined);
  }, [schluessel]);

  const laeuft = laeufe.some((lauf) => lauf.status === "laeuft" || lauf.status === "wartet");
  useEffect(lade, [lade]);
  useEffect(() => {
    if (!laeuft) return;
    const takt = window.setInterval(lade, 3000);
    return () => window.clearInterval(takt);
  }, [laeuft, lade]);

  async function starte(pfad: string) {
    setMeldung("");
    try {
      await frage(pfad, { methode: "POST", schluessel });
      lade();
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
  }

  async function uebernimm(wahl: Wahl) {
    try {
      const bisher = await frage<Wahl>("/sprache/wahl", { schluessel });
      await frage("/sprache/wahl", { methode: "PUT", daten: { ...bisher, ...wahl }, schluessel });
      setMeldung(`Übernommen: ${regler(wahl)}. Gilt ab dem nächsten Gespräch.`);
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
  }

  const sperre = eingesprochen === 0 || laeuft || gesperrt;

  return (
    <section className="spalte">
      <h2 className="etikett">TEST MIT DEN EINGESPROCHENEN SÄTZEN</h2>
      <button className="haupt" type="button" disabled={sperre} onClick={() => void starte("/sprache/testlaeufe")}>
        {laeuft ? "Test läuft …" : `Test laufen lassen (${eingesprochen} Sätze)`}
      </button>
      <button type="button" disabled={sperre} onClick={() => void starte("/sprache/testreihen")}>
        Regler automatisch durchprobieren (6 Läufe)
      </button>
      <p className="leise">Ein Lauf dauert etwa acht Sekunden je Satz und nimmt Stimme und Regler aus dem Sprach-Test. Das Durchprobieren testet sechs Regler-Stellungen nacheinander und zeigt, welche am schnellsten ist, ohne dir ins Wort zu fallen.</p>
      {meldung && <p className="leise" role="status">{meldung}</p>}

      {reihen.map((reihe) => (
        <div className="karte" key={reihe.reihe}>
          <div className="kartenkopf">
            <span>Regler im Vergleich</span>
            <span className="marke">{reihe.laeuft ? `${reihe.fertig}/${reihe.laeufe} fertig` : "fertig"}</span>
          </div>
          {reihe.rangliste.length === 0 && <span className="leise">Noch kein Lauf fertig.</span>}
          {reihe.rangliste.map((rang, platz) => (
            <div className="stimme" key={rang.id}>
              <div className="kartenkopf">
                <span>{platz + 1}. {regler(rang.einstellungen)}</span>
                <span className={`marke ${rang.brauchbar ? "gut" : "schlecht"}`}>{sek(rang.mitte)}</span>
              </div>
              <span className="leise">
                {rang.im_ziel} von {rang.anzahl} unter 1 s · {rang.abgeschnitten} abgeschnitten
                {rang.beurteilt > 0 ? ` · ${rang.passt} von ${rang.beurteilt} richtig reagiert` : ""}
                {rang.brauchbar ? "" : " · nicht brauchbar"}
              </span>
              {platz === 0 && rang.brauchbar && !reihe.laeuft && (
                <button type="button" onClick={() => void uebernimm(rang.einstellungen)}>Diese Einstellung übernehmen</button>
              )}
            </div>
          ))}
        </div>
      ))}

      {laeufe.filter((lauf) => lauf.status !== "wartet").map((lauf) => {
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
            <span className="leise">{uhrzeit(lauf.erstellt_am)} · {einstellung(lauf.einstellungen)}</span>
            <dl className="werte">
              <dt>Antwortzeit (Mitte)</dt><dd>{sek(z.mitte)}</dd>
              <dt>Langsamste</dt><dd>{sek(z.langsamste)}</dd>
              <dt>Richtig verstanden</dt><dd>{prozent(z.verstanden)}</dd>
              {z.beurteilt > 0 && <><dt>Richtig reagiert</dt><dd>{z.passt} von {z.beurteilt}</dd></>}
              {z.beurteilt > 0 && <><dt>Kurz genug</dt><dd>{z.knapp} von {z.beurteilt}</dd></>}
              {z.abgeschnitten > 0 && <><dt>Abgeschnitten</dt><dd className="warnung">{z.abgeschnitten}</dd></>}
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
                {e.urteil && !e.urteil.passt && <span className="fehler">Schiedsrichter: {e.urteil.grund}</span>}
                {e.urteil && e.urteil.passt && !e.urteil.knapp && <span className="leise">Schiedsrichter: zu lang. {e.urteil.grund}</span>}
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
