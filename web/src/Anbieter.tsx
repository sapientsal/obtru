import { useCallback, useEffect, useState } from "react";

import { frage } from "./server";
import { vorKurzem } from "./texte";

type Stand = { anbieter: string; wofuer: string; lage: "ok" | "knapp" | "leer" | "fehlt" | "fehler"; text: string; guthaben: string; aufladen: string; geprueft_am: string };

const LAGE: Record<Stand["lage"], { wort: string; farbe: string }> = {
  ok: { wort: "arbeitet", farbe: "gut" }, knapp: { wort: "wird knapp", farbe: "" }, leer: { wort: "Guthaben leer", farbe: "schlecht" },
  fehlt: { wort: "nicht eingerichtet", farbe: "schlecht" }, fehler: { wort: "Fehler", farbe: "schlecht" },
};

/** Die schlimmste Lage zuerst: Was leer ist oder klemmt, muss man sofort sehen. */
export function sortiert<S extends { lage: Stand["lage"] }>(stand: S[]): S[] {
  const rang = { leer: 0, fehler: 1, fehlt: 2, knapp: 3, ok: 4 };
  return [...stand].sort((a, b) => rang[a.lage] - rang[b.lage]);
}

/** Auf der Admin-Seite: wie es um KI-Modell, Stimme und Zuhören steht, mit Guthaben, wo der Anbieter es verrät. */
export function Anbieter({ schluessel }: { schluessel: string }) {
  const [stand, setStand] = useState<Stand[] | null>(null);
  const [laedt, setLaedt] = useState(false);
  const [fehler, setFehler] = useState("");
  const lade = useCallback((frisch = false) => {
    setLaedt(true);
    frage<Stand[]>(`/admin/anbieter${frisch ? "?frisch=true" : ""}`, { schluessel })
      .then((neu) => { setStand(neu); setFehler(""); }, (grund: Error) => setFehler(grund.message)).finally(() => setLaedt(false));
  }, [schluessel]);
  useEffect(() => lade(), [lade]);

  const schlimm = (stand ?? []).filter((s) => s.lage === "leer" || s.lage === "fehler" || s.lage === "fehlt");
  return (
    <section className="spalte eng">
      <div className="kopfzeile">
        <h2 className="etikett">ANBIETER{stand?.[0] ? ` · GEPRÜFT ${vorKurzem(stand[0].geprueft_am).toUpperCase()}` : ""}</h2>
        <button className="schlicht" type="button" disabled={laedt} onClick={() => lade(true)}>{laedt ? "PRÜFE …" : "NEU PRÜFEN"}</button>
      </div>
      {schlimm.length > 0 && (
        <p className="fehler" role="alert">{schlimm.map((s) => `${s.anbieter} (${s.wofuer}): ${s.text}`).join(" ")}</p>
      )}
      {fehler && <p className="fehler" role="alert">{fehler}</p>}
      <div className="raster">
        {sortiert(stand ?? []).map((s) => (
          <article className="karte" key={s.anbieter}>
            <div className="kartenkopf"><span>{s.anbieter}</span><span className={`marke ${LAGE[s.lage].farbe}`}>{LAGE[s.lage].wort}</span></div>
            <span className="leise">{s.wofuer}</span>
            <dl className="werte">
              <dt>Guthaben</dt><dd className={s.lage === "leer" ? "schlecht" : ""}>{s.guthaben || "–"}</dd>
              <dt>Aufladen</dt><dd>{s.aufladen}</dd>
            </dl>
            <span className={s.lage === "ok" ? "leise" : "fehler"}>{s.text}</span>
          </article>
        ))}
      </div>
    </section>
  );
}
