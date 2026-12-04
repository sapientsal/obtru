import { useCallback, useEffect, useState } from "react";

import type { Anfrage, PortaleStand } from "./Portal";
import { frage, holeAnsicht } from "./server";
import { vorKurzem } from "./texte";

const NAMEN: Record<string, string> = { crm: "CRM", accountable: "ACCOUNTABLE" };
const FRISCH_STUNDEN = 24;

/** Nur was laufend oder frisch ist: Antworten aus den letzten 24 Stunden. */
export function frische(anfragen: Anfrage[], jetzt = Date.now()): Anfrage[] {
  return anfragen.filter((a) => a.status === "laeuft" || jetzt - new Date(a.erstellt_am).getTime() < FRISCH_STUNDEN * 3600_000).slice(0, 4);
}

/** Auf der Seite Heute: was Obtru gerade in einem Portal nachschaut und was er gefunden hat. */
export function PortalAntworten({ schluessel }: { schluessel: string }) {
  const [anfragen, setAnfragen] = useState<Anfrage[]>([]);
  const [bild, setBild] = useState<{ id: string; adresse: string } | null>(null);

  const lade = useCallback(() => {
    frage<PortaleStand>("/portale", { schluessel }).then((stand) => setAnfragen(frische(stand.anfragen)), () => undefined);
  }, [schluessel]);
  useEffect(lade, [lade]);
  const laeuft = anfragen.some((a) => a.status === "laeuft");
  useEffect(() => {
    if (!laeuft) return;
    const takt = window.setInterval(lade, 2000);
    return () => window.clearInterval(takt);
  }, [laeuft, lade]);
  useEffect(() => () => { if (bild) URL.revokeObjectURL(bild.adresse); }, [bild]);

  function zeige(anfrage: Anfrage) {
    if (bild?.id === anfrage.id) return setBild(null);
    void holeAnsicht(`/portale/anfragen/${anfrage.id}/bild`, schluessel).then((adresse) => setBild({ id: anfrage.id, adresse }), () => undefined);
  }

  if (anfragen.length === 0) return null;
  return (
    <section className="spalte eng">
      <h2 className="etikett">AUS DEN PORTALEN</h2>
      <div className="karte liste">
        {anfragen.map((a) => (
          <div className="zeile hoch spalte-zeile" key={a.id}>
            <span className="zeilenkopf">
              <span><strong>{a.frage.replace(/ \(Davor im Gespräch:.*\)$/, "")}</strong>
                <span className="leise">{NAMEN[a.portal] ?? a.portal.toUpperCase()} · {vorKurzem(a.erstellt_am)}</span></span>
            </span>
            {a.status === "laeuft" && <span className="leise"><span className="punkt an" /> {a.schritt || "Schaue nach …"}</span>}
            {a.status === "fertig" && <span className="portalantwort">{a.antwort}</span>}
            {a.status === "fehler" && <span className="fehler">{a.fehler}</span>}
            {a.status === "fertig" && a.bild && (
              <button className="schlicht links" type="button" onClick={() => zeige(a)}>{bild?.id === a.id ? "BILD ZUKLAPPEN" : "WO ICH ES GELESEN HABE"}</button>
            )}
            {bild?.id === a.id && <img className="portalbild" src={bild.adresse} alt={`Die Seite, auf der die Antwort stand: ${a.quelle}`} />}
          </div>
        ))}
      </div>
    </section>
  );
}
