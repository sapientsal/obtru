export type Aufraeumvorschlag = {
  id: string; bereich: "ich" | "firma"; art: "veraltet" | "abgelaufen" | "doppelt" | "widerspruch"; frage: string; vorschlag: string; grund: string;
  antworten: string[]; eintraege: { id: string; text: string }[];
};

const KOPF: Record<Aufraeumvorschlag["art"], string> = { veraltet: "Stimmt das noch?", abgelaufen: "Gilt das noch?", doppelt: "Steht doppelt da", widerspruch: "Passt nicht zusammen" };

/** Wie die Knöpfe zu einem Vorschlag heißen. Der erste ist das, was Obtru vorschlägt. */
export function knoepfe(vorschlag: Pick<Aufraeumvorschlag, "art" | "eintraege">): { antwort: string; text: string }[] {
  if (vorschlag.art === "doppelt") return [{ antwort: "zusammen", text: "Zusammenführen" }, { antwort: "lassen", text: "Getrennt lassen" }];
  if (vorschlag.art === "widerspruch") return [{ antwort: "erstes", text: "Das Erste gilt" }, { antwort: "zweites", text: "Das Zweite gilt" }, { antwort: "lassen", text: "Beides bleibt" }];
  return [{ antwort: "stimmt", text: "Stimmt noch" }, { antwort: "vorbei", text: "Gilt nicht mehr" }];
}

/** Was Obtru nachts im Gedächtnis aufgefallen ist. Er ändert nichts selbst; erst der Tipp auf einen Knopf ändert etwas. */
export function Aufraeumen({ vorschlaege, entscheide }: { vorschlaege: Aufraeumvorschlag[]; entscheide: (id: string, antwort: string) => void }) {
  if (vorschlaege.length === 0) return null;
  return (
    <section className="spalte eng">
      <h2 className="gruppe">Aufräumen: wartet auf dich</h2>
      {vorschlaege.map((v) => (
        <div className="karte vorschlag" key={v.id}>
          <div className="kartenkopf"><span className="gold">{KOPF[v.art]}</span></div>
          {v.eintraege.map((e, stelle) => <p key={e.id}>{v.art === "widerspruch" ? `${stelle + 1}. ` : ""}{e.text}</p>)}
          {v.art === "doppelt" && <p className="leise">Zusammen wäre es: „{v.vorschlag}“</p>}
          {v.grund && <p className="leise">{v.grund}</p>}
          <div className={`knopfreihe ${v.art === "widerspruch" ? "" : "zwei"}`}>
            {knoepfe(v).map((k, stelle) => (
              <button key={k.antwort} className={stelle === 0 ? "haupt klein" : ""} type="button" onClick={() => entscheide(v.id, k.antwort)}>{k.text}</button>
            ))}
          </div>
        </div>
      ))}
      <p className="leise">Obtru ändert hier nichts von selbst. Was du änderst, bleibt unter „Früher“ und lässt sich zurückholen.</p>
    </section>
  );
}
