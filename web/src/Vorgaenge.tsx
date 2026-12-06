import { useState } from "react";

import { frage } from "./server";
import { datum } from "./texte";

export type Vorgang = {
  id: string; status: "wartet" | "entwurf" | "erledigt" | "beendet"; betreff: string; an_name: string; faellig_am: string;
  versuche: number; hoechstens: number; verlauf: { am: string; text: string }[]; entwurf_id: string | null;
};
type Stand = "fertig" | "laeuft" | "wartet";
type Schritt = { text: string; stand: Stand };

const WORT: Record<Stand, string> = { fertig: "erledigt", laeuft: "läuft …", wartet: "danach" };

/** Die Schritte eines Vorgangs: was schon geschah, was gerade läuft und was als Nächstes kommt. */
export function schritte(vorgang: Vorgang): Schritt[] {
  const bisher: Schritt[] = vorgang.verlauf.map((eintrag) => ({ text: `${eintrag.text} · ${datum(eintrag.am)}`, stand: "fertig" }));
  if (vorgang.status === "erledigt" || vorgang.status === "beendet") return bisher;
  const naechster = vorgang.versuche + 1;
  if (vorgang.status === "entwurf") {
    return [...bisher, { text: `Nachfassen (${naechster}. Mal) liegt bei „Braucht dein Ja“`, stand: "laeuft" },
      { text: "Danach wieder auf Antwort warten", stand: "wartet" }];
  }
  const danach = vorgang.versuche < vorgang.hoechstens
    ? `Kommt nichts: Nachfassen (${naechster}. Mal) vorbereiten, du gibst frei`
    : "Kommt nichts: aufhören und dir Bescheid sagen";
  return [...bisher, { text: `Auf Antwort warten bis ${datum(vorgang.faellig_am)}`, stand: "laeuft" }, { text: danach, stand: "wartet" }];
}

/** Vorgänge, die Obtru im Blick behält, mit ihren Schritten. Laufende lassen sich beenden. */
export function Vorgaenge({ schluessel, vorgaenge, geaendert }: { schluessel: string; vorgaenge: Vorgang[]; geaendert: () => void }) {
  const [offen, setOffen] = useState<string | null>(null);
  if (vorgaenge.length === 0) return null;
  const laufend = vorgaenge.filter((v) => v.status === "wartet" || v.status === "entwurf").length;

  async function beende(id: string) {
    await frage(`/post/vorgaenge/${id}/beenden`, { methode: "POST", schluessel }).catch(() => undefined);
    geaendert();
  }

  return (
    <section className="spalte eng">
      <h2 className="etikett">IM BLICK · {laufend}</h2>
      {vorgaenge.map((vorgang) => {
        const zu = vorgang.status === "erledigt" ? "ERLEDIGT" : vorgang.status === "beendet" ? "BEENDET" : vorgang.status === "entwurf" ? "WARTET AUF DEIN JA" : "IN BEARBEITUNG";
        return (
          <div className={`karte vorgang ${vorgang.status}`} key={vorgang.id}>
            <button className="vorgangkopf" type="button" aria-expanded={offen === vorgang.id} onClick={() => setOffen(offen === vorgang.id ? null : vorgang.id)}>
              <span className="tippkopf"><span className={vorgang.status === "erledigt" ? "gruen" : "gold"}>{zu}</span><span>{offen === vorgang.id ? "WENIGER" : "SCHRITTE"}</span></span>
              <strong>Antwort von {vorgang.an_name || "…"}</strong>
              <span className="leise">„{vorgang.betreff || "ohne Betreff"}“ · {vorgang.versuche === 0 ? "noch nicht nachgefasst" : `${vorgang.versuche}-mal nachgefasst`}</span>
            </button>
            {offen === vorgang.id && (
              <>
                <ol className="schritte liste-schritte">
                  {schritte(vorgang).map((schritt, nr) => (
                    <li className={schritt.stand} key={nr}><span>{schritt.text}</span><span>{WORT[schritt.stand]}</span></li>
                  ))}
                </ol>
                {(vorgang.status === "wartet" || vorgang.status === "entwurf") && (
                  <button type="button" onClick={() => void beende(vorgang.id)}>Nicht mehr verfolgen</button>
                )}
              </>
            )}
          </div>
        );
      })}
    </section>
  );
}
