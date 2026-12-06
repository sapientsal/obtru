import { useCallback, useEffect, useState } from "react";

import { frage } from "./server";
import { vorKurzem } from "./texte";

export type Antwort = {
  id: string; haendler_name: string; von: string; betreff: string; auszug: string; art: string; zusammenfassung: string; erhalten_am: string;
  erledigt: boolean;
};

export const ARTEN: Record<string, string> = {
  interessiert: "Interessiert", frage: "Frage", abmelden: "Will keine Listen mehr", abwesend: "Abwesend", sonstiges: "Antwort",
};

/** Die offenen Antworten zuerst, darin die Interessierten vorn. */
export function sortiert(antworten: Antwort[]): Antwort[] {
  const rang = (a: Antwort) => (a.erledigt ? 10 : 0) + ["interessiert", "frage", "sonstiges", "abmelden", "abwesend"].indexOf(a.art);
  return [...antworten].sort((a, b) => rang(a) - rang(b) || b.erhalten_am.localeCompare(a.erhalten_am));
}

/** Was die Händler auf die Mails geantwortet haben, eingeordnet. Erledigtes rutscht nach unten. */
export function HaendlerAntworten({ schluessel }: { schluessel: string }) {
  const [antworten, setAntworten] = useState<Antwort[] | null>(null);
  const [offen, setOffen] = useState<string | null>(null);
  const lade = useCallback(() => { frage<Antwort[]>("/angebote/mails/antworten", { schluessel }).then(setAntworten, () => undefined); }, [schluessel]);
  useEffect(lade, [lade]);
  if (!antworten) return null;
  if (antworten.length === 0) {
    return <p className="leer">Noch keine Antworten. Ich schaue jede Stunde in deinem Gmail nach, wer auf eine Mail mit Listen geantwortet hat.</p>;
  }
  const neu = antworten.filter((a) => !a.erledigt).length;
  return (
    <section className="karte spalte antworten">
      <span className="leise">{neu ? `${neu} ${neu === 1 ? "neue Antwort" : "neue Antworten"} von Händlern` : "Antworten von Händlern"}</span>
      <div className="mailliste">
        {sortiert(antworten).slice(0, 20).map((a) => (
          <div className={`mailzeile${a.erledigt ? " erledigt" : ""}`} key={a.id}>
            <button className="mailzeilenkopf" type="button" aria-expanded={offen === a.id} onClick={() => setOffen(offen === a.id ? null : a.id)}>
              <span className="mailwer">
                <strong>{a.haendler_name}</strong>
                <span>{a.zusammenfassung}</span>
                <span className="leise">{vorKurzem(a.erhalten_am)} · {a.von}</span>
              </span>
              <span className={`stueck art-${a.art}`}>{ARTEN[a.art] ?? a.art}</span>
            </button>
            {offen === a.id && (
              <div className="mailansicht">
                <div className="mailkoerper">{a.betreff ? `${a.betreff}\n\n` : ""}{a.auszug}</div>
                {!a.erledigt && <button type="button" onClick={() => {
                  frage(`/angebote/mails/antworten/${a.id}/erledigt`, { methode: "POST", schluessel }).then(lade, () => undefined);
                }}>Erledigt</button>}
              </div>
            )}
          </div>
        ))}
      </div>
    </section>
  );
}
