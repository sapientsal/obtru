import { useEffect, useState } from "react";

import { ERGEBNIS } from "./Anrufe";
import { frage } from "./server";

export type Person = {
  name: string; anrufe: number; gesamt: number | null; trend: number | null; ergebnisse: Record<string, number>;
  phasen: { phase: string; name: string; schnitt: number | null }[]; redeanteil: number | null; fragen: number | null;
  einwaende: { gut: number; ausbaufaehig: number; uebergangen: number };
  folgen: { erledigt: number; offen: number; ueberfaellig: number; ohne_freigabe: number }; staerken: string[]; schwaechen: string[];
};
type Team = { tage: number; mindestens_anrufe: number; personen: Person[] };

const komma = (wert: number) => wert.toFixed(1).replace(".", ",");

/** Die Entwicklung der Gesamtnote in Worten, etwa „+0,8 gegenüber den Anrufen davor“. */
export function trendText(trend: number | null): string {
  if (trend === null) return "";
  if (Math.abs(trend) < 0.3) return "gleichbleibend";
  return `${trend > 0 ? "+" : "−"}${komma(Math.abs(trend))} gegenüber den Anrufen davor`;
}

/** Wie den Folgeaufgaben aus Anrufen nachgegangen wird, in einem Satz. */
export function folgenText(folgen: Person["folgen"]): string {
  const gesamt = folgen.erledigt + folgen.offen;
  if (gesamt === 0) return folgen.ohne_freigabe ? `${folgen.ohne_freigabe} ${folgen.ohne_freigabe === 1 ? "Anruf wartet" : "Anrufe warten"} auf die Freigabe der Folgeschritte` : "noch keine Folgeaufgaben aus Anrufen";
  const teile = [`${folgen.erledigt} von ${gesamt} erledigt`];
  if (folgen.ueberfaellig) teile.push(`${folgen.ueberfaellig} überfällig`);
  if (folgen.ohne_freigabe) teile.push(`${folgen.ohne_freigabe} ${folgen.ohne_freigabe === 1 ? "Anruf" : "Anrufe"} ohne Freigabe`);
  return teile.join(" · ");
}

/** Die Übersicht für die Leitung: je Person Zahlen und Schwerpunkte aus ihren Anrufen. Kein Wortlaut, kein Coaching-Text. */
export function AnrufeTeam({ schluessel, zurueck }: { schluessel: string; zurueck: () => void }) {
  const [tage, setTage] = useState(30);
  const [team, setTeam] = useState<Team | null>(null);
  const [fehler, setFehler] = useState("");
  useEffect(() => {
    frage<Team>(`/anrufe/team?tage=${tage}`, { schluessel }).then(setTeam, (grund) => setFehler(grund instanceof Error ? grund.message : "Fehler"));
  }, [schluessel, tage]);
  return (
    <main className="seite mitleiste anruf">
      <div className="kopfzeile"><span className="etikett">Anrufe im Team</span><button className="schlicht" type="button" onClick={zurueck}>Zurück</button></div>
      <h1 className="links">Anrufe im Team</h1>
      <section className="spalte auswertung">
        <p className="leise breit">Du siehst Zahlen und Schwerpunkte, die Obtru aus den ausgewerteten Anrufen errechnet. Mitschrift und Coaching bleiben bei der Person selbst. Das wissen deine Leute: Es steht auf ihrer Seite „Anrufe“.</p>
        <div className="marken">{[7, 30, 90].map((t) => <button key={t} type="button" className={`marke ${t === tage ? "stark" : ""}`} onClick={() => setTage(t)}>{t} Tage</button>)}</div>
        {fehler && <p className="karte">{fehler}</p>}
        {team && team.personen.length === 0 && <p className="karte leise">In diesem Zeitraum wurde noch kein Anruf ausgewertet.</p>}
        {team?.personen.map((p) => (
          <div className="karte" key={p.name}>
            <div className="phasenkopf"><strong>{p.name}</strong><span className="leise">{p.anrufe} {p.anrufe === 1 ? "Anruf" : "Anrufe"}</span></div>
            <div className="zahlen">
              <div><b>{p.gesamt === null ? "–" : komma(p.gesamt)}</b><span>Note von 10</span></div>
              <div><b>{p.redeanteil === null ? "–" : `${p.redeanteil} %`}</b><span>Redeanteil</span></div>
              <div><b>{p.fragen === null ? "–" : komma(p.fragen)}</b><span>Fragen je Anruf</span></div>
              <div><b>{p.folgen.erledigt}/{p.folgen.erledigt + p.folgen.offen}</b><span>Folgeaufgaben erledigt</span></div>
            </div>
            {trendText(p.trend) && <p className="leise">Entwicklung: {trendText(p.trend)}</p>}
            <div className="marken">{Object.entries(p.ergebnisse).map(([art, zahl]) => <span className="marke" key={art}>{zahl}× {ERGEBNIS[art] ?? art}</span>)}</div>
            {p.phasen.filter((f) => f.schnitt !== null).map((f) => (
              <div className="phasenkopf" key={f.phase}><span>{f.name}</span>
                <span className="noten" aria-label={`${komma(f.schnitt ?? 0)} von 5`}>{[1, 2, 3, 4, 5].map((n) => <i key={n} className={n <= Math.round(f.schnitt ?? 0) ? "voll" : ""} />)}</span></div>
            ))}
            <p className="leise">Folgeschritte: {folgenText(p.folgen)}</p>
            {p.anrufe < team.mindestens_anrufe ? <p className="leise">Für Stärken und Schwächen braucht es mindestens {team.mindestens_anrufe} Anrufe.</p> : <>
              {p.schwaechen.length > 0 && <><span className="etikett">WORAN ZU ARBEITEN IST</span><ul className="punkte">{p.schwaechen.map((s) => <li key={s}>{s}</li>)}</ul></>}
              {p.staerken.length > 0 && <><span className="etikett">WAS GUT LÄUFT</span><ul className="punkte">{p.staerken.map((s) => <li key={s}>{s}</li>)}</ul></>}
              {p.schwaechen.length === 0 && p.staerken.length === 0 && <p className="leise">Nichts Auffälliges.</p>}
            </>}
          </div>
        ))}
      </section>
    </main>
  );
}
