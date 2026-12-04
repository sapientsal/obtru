import { useCallback, useEffect, useState } from "react";

import { eigenesAbo, pushLage, schalteAus, schalteEin } from "./push";
import { frage } from "./server";
import { vorKurzem } from "./texte";

type Wahl = { aus: string[]; ruhe_ab: number; ruhe_bis: number };
type Stand = {
  schluessel: string | null; arten: Record<string, string>; einstellungen: Wahl;
  geraete: { geraet: string; endpunkt: string; zuletzt_am: string | null }[];
  letzte: { id: string; art: string; titel: string; text: string; status: string; erstellt_am: string }[];
};

const STATUS: Record<string, string> = { gesendet: "", still: "still (Ruhezeit oder aus)", gedrosselt: "zurückgehalten", ohne_geraet: "kein Gerät" };

/** Die Ruhezeit als Satz, etwa „Nachts von 21 bis 7 Uhr ist Ruhe.“ */
export function ruheText(ab: number, bis: number): string {
  return ab === bis ? "Keine Ruhezeit." : `Von ${ab} bis ${bis} Uhr ist Ruhe. Was dann geschieht, siehst du am Morgen in Obtru.`;
}

/** In den Einstellungen: Mitteilungen aufs Handy einschalten, Arten wählen, Probe schicken, sehen, was zuletzt kam. */
export function Mitteilungen({ schluessel }: { schluessel: string }) {
  const [stand, setStand] = useState<Stand | null>(null);
  const [hier, setHier] = useState<string | null>(null);
  const [meldung, setMeldung] = useState("");
  const [arbeitet, setArbeitet] = useState(false);
  const lage = pushLage();

  const lade = useCallback(() => {
    frage<Stand>("/mitteilungen", { schluessel }).then(setStand, () => undefined);
    void eigenesAbo().then((abo) => setHier(abo?.endpoint ?? null), () => undefined);
  }, [schluessel]);
  useEffect(lade, [lade]);

  async function tue(arbeit: () => Promise<string>) {
    setArbeitet(true);
    setMeldung("");
    try {
      setMeldung(await arbeit());
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt.");
    }
    setArbeitet(false);
    lade();
  }

  if (!stand) return null;
  const angemeldet = Boolean(hier && stand.geraete.some((g) => g.endpunkt === hier));
  const wahl = stand.einstellungen;
  const umschalten = (art: string) => void tue(async () => {
    const aus = wahl.aus.includes(art) ? wahl.aus.filter((a) => a !== art) : [...wahl.aus, art];
    await frage("/mitteilungen/einstellungen", { methode: "PUT", schluessel, daten: { ...wahl, aus } });
    return "";
  });

  return (
    <section className="karte spalte mitteilungen">
      <div className="kartenkopf"><span>Mitteilungen aufs Handy</span>
        <span className={`chip ${angemeldet ? "gruen" : "grau"}`}>{angemeldet ? "an auf diesem Gerät" : "aus"}</span></div>
      <span className="leise">Obtru meldet sich von selbst: morgens mit dem Briefing, wenn etwas dein Ja braucht, wenn jemand antwortet
        oder etwas schiefgeht. Nur ein kurzer Hinweis, keine Inhalte von Mails.</span>
      {!stand.schluessel && <span className="fehler">Auf diesem Server sind Mitteilungen noch nicht eingerichtet (Tresor fehlt).</span>}
      {lage === "ios_installieren" && (
        <p className="hinweistext">Am iPhone gehen Mitteilungen nur, wenn Obtru auf dem Home-Bildschirm liegt: In Safari unten auf
          „Teilen“ tippen, dann „Zum Home-Bildschirm“. Danach Obtru dort öffnen und hier einschalten.</p>
      )}
      {lage === "nicht_moeglich" && <span className="leise">Dieser Browser kann keine Mitteilungen empfangen.</span>}
      {lage === "geht" && stand.schluessel && (
        <div className="knopfzeile">
          {angemeldet ? (<>
            <button type="button" disabled={arbeitet} onClick={() => void tue(async () => {
              await frage("/mitteilungen/probe", { methode: "POST", schluessel });
              return "Probe ist unterwegs. Sie kommt in ein paar Sekunden.";
            })}>Probe schicken</button>
            <button className="schlicht" type="button" disabled={arbeitet} onClick={() => void tue(async () => {
              await schalteAus(schluessel);
              return "Auf diesem Gerät ausgeschaltet.";
            })}>Auf diesem Gerät aus</button>
          </>) : (
            <button className="haupt" type="button" disabled={arbeitet} onClick={() => void tue(async () => {
              await schalteEin(schluessel, stand.schluessel!);
              return "Eingeschaltet. Tippe auf „Probe schicken“, um es zu sehen.";
            })}>{arbeitet ? "Schalte ein …" : "Auf diesem Gerät einschalten"}</button>
          )}
        </div>
      )}
      {meldung && <span className="leise" role="status">{meldung}</span>}
      <div className="arten">
        {Object.entries(stand.arten).map(([art, name]) => (
          <label className="haken" key={art}>
            <input type="checkbox" checked={!wahl.aus.includes(art)} disabled={arbeitet} onChange={() => umschalten(art)} />{name}
          </label>
        ))}
      </div>
      <span className="leise">{ruheText(wahl.ruhe_ab, wahl.ruhe_bis)}</span>
      {stand.geraete.length > 0 && <span className="leise">Angemeldet: {stand.geraete.map((g) => g.geraet || "Gerät").join(", ")}</span>}
      {stand.letzte.length > 0 && (
        <details className="briefingpunkte">
          <summary>Zuletzt gemeldet</summary>
          {stand.letzte.slice(0, 8).map((m) => (
            <div key={m.id}><span className="bereichsname">{vorKurzem(m.erstellt_am)}{STATUS[m.status] ? ` · ${STATUS[m.status]}` : ""}</span>
              <p>{m.titel}{m.text ? `: ${m.text}` : ""}</p></div>
          ))}
        </details>
      )}
    </section>
  );
}
