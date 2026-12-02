import { useCallback, useEffect, useState } from "react";

import { prozent, SYMBOL, type Agent, type AgentenStand } from "./Agenten";
import { ARTEN, sortiert, type Antwort } from "./Antworten";
import { frage } from "./server";
import { vorKurzem } from "./texte";

type Lage = { wartet: number; faellig: number; antworten: number; termine: number };

const anzahl = (n: number, eins: string, viele: string) => `${n} ${n === 1 ? eins : viele}`;

/** Die Kurzlage unter der Begrüßung, etwa „2 Dinge brauchen dein Ja, 3 Händler haben geantwortet, 1 Termin heute.“ */
export function kurzlage({ wartet, faellig, antworten, termine }: Lage): string {
  const teile = [
    wartet > 0 ? `${anzahl(wartet, "Sache braucht", "Dinge brauchen")} dein Ja` : "",
    faellig > 0 ? `${anzahl(faellig, "Aufgabe ist", "Aufgaben sind")} heute fällig` : "",
    antworten > 0 ? `${anzahl(antworten, "Händler hat", "Händler haben")} geantwortet` : "",
    termine > 0 ? `${anzahl(termine, "Termin", "Termine")} heute` : "",
  ].filter(Boolean);
  return teile.length ? `${teile.join(", ")}.` : "Alles ruhig. Nichts wartet auf dich.";
}

type Kennzahlen = { listen: number; gesendet: number; antworten: number; interessiert: number; genutzt: boolean };

/** Die Kacheln eines Bereichs. Heute nur die Händler-Angebote; erscheinen erst, wenn es dort schon Listen gibt. */
export function Kacheln({ schluessel, oeffne }: { schluessel: string; oeffne: () => void }) {
  const [zahlen, setZahlen] = useState<Kennzahlen | null>(null);
  useEffect(() => { frage<Kennzahlen>("/angebote/kennzahlen", { schluessel }).then(setZahlen, () => undefined); }, [schluessel]);
  if (!zahlen?.genutzt) return null;
  const kachel = (was: string, wert: number, klein: string) => (
    <button type="button" className="kachel" onClick={oeffne} key={was}>
      <span className="was">{was}</span><span className="wert">{wert}</span><span className="klein">{klein}</span>
    </button>
  );
  return (
    <section className="kachelbereich" aria-label="Händler-Angebote in Zahlen">
      <span className="bereichsname">Händler-Angebote · letzte 7 Tage</span>
      <div className="kacheln">
        {kachel("Listen", zahlen.listen, "eingegangen")}
        {kachel("Gesendet", zahlen.gesendet, "Mails an Händler")}
        {kachel("Antworten", zahlen.antworten, "ohne Abwesenheitsnotizen")}
        {kachel("Interessiert", zahlen.interessiert, "Händler wollen kaufen")}
      </div>
    </section>
  );
}

/** Auf „Braucht dein Ja“: Mails an Händler, die bereitliegen. */
export function AngeboteJa({ zahl, oeffne }: { zahl: number; oeffne: () => void }) {
  if (zahl <= 0) return null;
  return (
    <div className="karte jakarte">
      <span className="bereichsname gold">Händler-Angebote</span>
      <strong>{anzahl(zahl, "Mail an einen Händler liegt", "Mails an Händler liegen")} bereit</strong>
      <span className="leise">Geschrieben aus den neuen Listen. Du siehst jede Mail, bevor sie rausgeht.</span>
      <div className="knopfreihe zwei"><button className="haupt" type="button" onClick={oeffne}>Ansehen und senden</button></div>
    </div>
  );
}

/** Was ein Agent gerade tut oder zuletzt getan hat, in einer Zeile. */
export function agentZeile(agent: Agent): { text: string; zustand: "laeuft" | "fehler" | "bereit"; wie: number | null } {
  const lauf = agent.laeuft[0];
  if (lauf) return { text: lauf.schritt || lauf.aufgabe, zustand: "laeuft", wie: prozent(lauf) };
  const zuletzt = agent.zuletzt[0];
  if (!zuletzt) return { text: "Noch nichts getan", zustand: "bereit", wie: null };
  const was = zuletzt.status === "fehler" ? zuletzt.fehler : zuletzt.ergebnis || zuletzt.aufgabe;     // „Fehler“ steht schon im Schild
  return { text: `${vorKurzem(zuletzt.beendet_am ?? zuletzt.begonnen_am)}: ${was}`, zustand: zuletzt.status === "fehler" ? "fehler" : "bereit", wie: null };
}

const CHIP = { laeuft: ["gruen", "läuft"], fehler: ["warn", "Fehler"], bereit: ["grau", "bereit"] } as const;

/** Rechts auf der Übersicht: die Agenten als Kacheln. Wer arbeitet, leuchtet; wer bereit ist, bleibt still. */
export function AgentenKarte({ schluessel, zuAgenten }: { schluessel: string; zuAgenten: () => void }) {
  const [stand, setStand] = useState<AgentenStand | null>(null);
  const lade = useCallback(() => { frage<AgentenStand>("/agenten", { schluessel }).then(setStand, () => undefined); }, [schluessel]);
  useEffect(lade, [lade]);
  useEffect(() => {
    const uhr = window.setInterval(lade, stand?.arbeitet ? 3000 : 30000);
    return () => window.clearInterval(uhr);
  }, [stand?.arbeitet, lade]);
  if (!stand) return null;
  return (
    <section className="karte spalte agentenkarte">
      <div className="kartenkopf"><span>Deine Agenten</span><button className="schlicht" type="button" onClick={zuAgenten}>Alle ansehen</button></div>
      <div className="agentkacheln">
        {stand.agenten.map((agent) => {
          const { text, zustand, wie } = agentZeile(agent);
          const [farbe, wort] = CHIP[zustand];
          return (
            <button type="button" className={`agentkachel ${zustand}`} key={agent.id} onClick={zuAgenten}>
              <span className="oben">
                <span className="symbol" aria-hidden="true">
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">{SYMBOL[agent.id]}</svg>
                </span>
                <span className={`chip ${farbe}`}>{wort}</span>
              </span>
              <b>{agent.name}</b>
              {zustand !== "bereit" && <span className="leise">{text}</span>}
              {wie != null && <span className="balken"><span style={{ width: `${wie}%` }} /></span>}
            </button>
          );
        })}
      </div>
    </section>
  );
}

/** Rechts auf der Übersicht: die neuesten offenen Antworten der Händler. Nur wenn es welche gibt. */
export function HaendlerKarte({ schluessel, oeffne }: { schluessel: string; oeffne: () => void }) {
  const [antworten, setAntworten] = useState<Antwort[]>([]);
  useEffect(() => { frage<Antwort[]>("/angebote/mails/antworten", { schluessel }).then(setAntworten, () => undefined); }, [schluessel]);
  const offen = sortiert(antworten.filter((a) => !a.erledigt));
  if (!offen.length) return null;
  return (
    <section className="karte spalte haendlerkarte">
      <div className="kartenkopf"><span>Antworten von Händlern</span><button className="schlicht" type="button" onClick={oeffne}>Alle</button></div>
      {offen.slice(0, 4).map((a) => (
        <button type="button" className="antwortkurz" key={a.id} onClick={oeffne}>
          <span className="oben"><b>{a.haendler_name}</b>
            <span className={`chip ${a.art === "interessiert" ? "gruen" : a.art === "abmelden" ? "warn" : "grau"}`}>{ARTEN[a.art] ?? a.art}</span></span>
          {a.zusammenfassung && <span className="leise">{a.zusammenfassung}</span>}
        </button>
      ))}
    </section>
  );
}
