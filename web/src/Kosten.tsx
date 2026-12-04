import { useEffect, useState } from "react";

import { frage } from "./server";
import { betrag } from "./texte";

type Teile = { denken: number; sprechen: number; zuhoeren: number; verworfen: number };
type Zeile = {
  firma: string; nutzer: string; antworten: number; minuten: number; summe: number; teile: Teile;
  je_minute: number | null; je_antwort: number | null; antwortzeit_ms: number | null;
};
type Preis = { art: string; modell: string; geprueft: boolean } & Record<string, number | string | boolean>;
type Bericht = {
  nutzer: Zeile[]; preise: Preis[];
  gesamt: { antworten: number; minuten: number; summe: number; teile: Teile; je_minute: number | null; je_antwort: number | null };
};

const TEILE: [keyof Teile, string][] = [
  ["zuhoeren", "Zuhören"], ["denken", "Denken"], ["sprechen", "Stimme"], ["verworfen", "Umsonst vorbereitet"],
];
const EINHEIT: Record<string, string> = { denken: "$ je 1 Mio. Token", sprechen: "$ je 1.000 Zeichen", zuhoeren: "$ je Minute" };
const anteil = (teil: number, summe: number) => (summe ? `${Math.round((teil / summe) * 100)} %` : "–");

/** Kostenrechnung pro Nutzer: gemessene Kosten und Hochrechnung auf den Monat. */
export function Kosten({ schluessel }: { schluessel: string }) {
  const [bericht, setBericht] = useState<Bericht | null>(null);
  const [minuten, setMinuten] = useState(20);
  const [tage, setTage] = useState(21);

  useEffect(() => {
    frage<Bericht>("/admin/kosten", { schluessel }).then(setBericht, () => undefined);
  }, [schluessel]);

  if (!bericht) return null;
  const g = bericht.gesamt;
  const monat = g.je_minute === null ? null : g.je_minute * minuten * tage;

  return (
    <section className="spalte">
      <h1>Kosten der Sprache</h1>
      <p className="leise">Laufender Monat, gemessen an echten Gesprächen. Beträge in US-Dollar, weil die Anbieter so abrechnen.</p>
      <div className="raster">
        <article className="karte">
          <div className="kartenkopf"><span>Gemessen</span><span className="marke">{g.antworten} Antworten</span></div>
          <dl className="werte">
            <dt>Sprechzeit</dt><dd>{g.minuten.toLocaleString("de-DE")} Min.</dd>
            <dt>Kosten gesamt</dt><dd>{betrag(g.summe)}</dd>
            <dt>Je Gesprächsminute</dt><dd>{betrag(g.je_minute)}</dd>
            <dt>Je Antwort</dt><dd>{betrag(g.je_antwort)}</dd>
            {TEILE.map(([teil, name]) => (
              <span className="paar" key={teil}><dt>{name}</dt><dd>{betrag(g.teile[teil])} · {anteil(g.teile[teil], g.summe)}</dd></span>
            ))}
          </dl>
        </article>
        <article className="karte">
          <div className="kartenkopf"><span>Hochrechnung je Nutzer</span></div>
          <label>Gesprächsminuten pro Arbeitstag
            <input type="number" min={1} max={480} value={minuten} onChange={(e) => setMinuten(Number(e.target.value) || 0)} />
          </label>
          <label>Arbeitstage pro Monat
            <input type="number" min={1} max={31} value={tage} onChange={(e) => setTage(Number(e.target.value) || 0)} />
          </label>
          <dl className="werte">
            <dt>Sprechzeit im Monat</dt><dd>{(minuten * tage).toLocaleString("de-DE")} Min.</dd>
            <dt>Kosten je Nutzer und Monat</dt><dd className="gross">{monat === null ? "noch keine Messwerte" : betrag(monat)}</dd>
          </dl>
          <p className="leise">Nur Sprache. Mails, Briefing und nächtliche Abrufe kommen dazu, sobald es sie gibt.</p>
        </article>
      </div>

      {bericht.nutzer.length > 0 && (
        <>
          <h2 className="etikett">JE NUTZER</h2>
          <div className="raster">
            {bericht.nutzer.map((n) => (
              <article className="karte" key={`${n.firma}-${n.nutzer}`}>
                <div className="kartenkopf"><span>{n.nutzer}</span><span className="marke">{betrag(n.summe)}</span></div>
                <dl className="werte">
                  <dt>Firma</dt><dd>{n.firma}</dd>
                  <dt>Antworten</dt><dd>{n.antworten}</dd>
                  <dt>Sprechzeit</dt><dd>{n.minuten.toLocaleString("de-DE")} Min.</dd>
                  <dt>Je Minute</dt><dd>{betrag(n.je_minute)}</dd>
                  <dt>Antwortzeit (Mitte)</dt>
                  <dd>{n.antwortzeit_ms === null ? "–" : `${(n.antwortzeit_ms / 1000).toFixed(2).replace(".", ",")} s`}</dd>
                </dl>
              </article>
            ))}
          </div>
        </>
      )}

      <h2 className="etikett">PREISLISTE</h2>
      <div className="karte liste">
        {bericht.preise.map((p) => (
          <div className="zeile" key={`${p.art}-${p.modell}`}>
            <span>{p.modell}<span className="leise"> · {EINHEIT[p.art]}</span></span>
            <span className="leise">
              {Object.entries(p).filter(([k, w]) => typeof w === "number" && k !== "cache_geschrieben").map(([, w]) => String(w).replace(".", ",")).join(" / ")}
              {p.geprueft ? "" : " · ungeprüft"}
            </span>
          </div>
        ))}
      </div>
    </section>
  );
}
