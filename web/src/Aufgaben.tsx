import { useCallback, useEffect, useState } from "react";

import { Aufgabe, type AufgabenEintrag, type Person } from "./Aufgabe";
import { NeueAufgabe } from "./NeueAufgabe";
import { frage } from "./server";

export type AufgabenStand = { aufgaben: AufgabenEintrag[]; personen: Person[]; heute: string; sortiert: boolean };
type Filter = "alle" | "meine" | "obtru" | "zusage";

const FILTER: [Filter, string][] = [["alle", "Alle"], ["meine", "Meine"], ["obtru", "Von Obtru"], ["zusage", "Zusagen"]];

/** Welche Aufgaben ein Filter zeigt. */
export function passt(aufgabe: AufgabenEintrag, filter: Filter): boolean {
  if (filter === "meine") return aufgabe.fuer.ich;
  if (filter === "obtru") return aufgabe.herkunft === "nebenbei" || aufgabe.herkunft === "meeting";
  if (filter === "zusage") return aufgabe.art === "zusage";
  return true;
}

/** Die Aufgaben: eigene und von Obtru herausgehörte, mit Frist, Person und Herkunft. */
export function Aufgaben({ schluessel, sprechen, geaendert }: { schluessel: string; sprechen: () => void; geaendert?: () => void }) {
  const [stand, setStand] = useState<AufgabenStand | null>(null);
  const [filter, setFilter] = useState<Filter>("alle");
  const [meldung, setMeldung] = useState("");

  const lade = useCallback(() => {
    frage<AufgabenStand>("/aufgaben", { schluessel }).then(setStand, (grund: Error) => setMeldung(grund.message));
  }, [schluessel]);

  useEffect(lade, [lade]);
  useEffect(() => {
    if (!stand?.sortiert) return;
    const takt = window.setInterval(lade, 2500);
    return () => window.clearInterval(takt);
  }, [stand?.sortiert, lade]);

  async function sende(pfad: string, methode: string, daten?: unknown) {
    setMeldung("");
    try {
      await frage(pfad, { methode, daten, schluessel });
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
      lade();
      throw grund;
    }
    lade();
    geaendert?.();
  }

  if (!stand) return <main className="seite mitleiste"><p className="leise">{meldung || "Lade …"}</p></main>;

  const sichtbar = stand.aufgaben.filter((a) => passt(a, filter));
  const offen = sichtbar.filter((a) => a.status !== "erledigt");
  const erledigt = sichtbar.filter((a) => a.status === "erledigt");
  const anzahl = stand.aufgaben.filter((a) => a.status === "offen").length;
  const zeige = (a: AufgabenEintrag) => (
    <Aufgabe key={a.id + a.status + a.titel + a.faellig_am} aufgabe={a} heute={stand.heute} personen={stand.personen}
      sende={(pfad, methode, daten) => sende(pfad, methode, daten).catch(() => undefined)} />
  );

  return (
    <main className="seite mitleiste">
      <div className="kopfzeile"><span className="etikett">{anzahl} OFFEN</span></div>
      <h1 className="links">Aufgaben</h1>
      <div className="reiter vier" role="tablist">
        {FILTER.map(([id, name]) => (
          <button key={id} type="button" role="tab" aria-selected={filter === id} onClick={() => setFilter(id)}>{name}</button>
        ))}
      </div>
      <NeueAufgabe heute={stand.heute} personen={stand.personen} sende={sende} sprechen={sprechen} />
      {stand.sortiert && <p className="lernt" role="status"><span className="punkt an" />Obtru sucht gerade nach Aufgaben aus dem Gespräch …</p>}
      {meldung && <p className="fehler" role="alert">{meldung}</p>}
      <section className="spalte eng">{offen.map(zeige)}</section>
      {offen.length === 0 && (
        <p className="leer">{filter === "alle"
          ? "Nichts offen. Tippe eine Aufgabe ein oder sag sie mir im Gespräch, zum Beispiel: „Trag ein, dass ich morgen den Steuerberater anrufe.“"
          : "Hier ist gerade nichts offen."}</p>
      )}
      {erledigt.length > 0 && (
        <section className="spalte eng">
          <h2 className="gruppe">Erledigt</h2>
          {erledigt.map(zeige)}
        </section>
      )}
    </main>
  );
}
