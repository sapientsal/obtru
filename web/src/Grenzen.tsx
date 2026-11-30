import { useState } from "react";

import { type AdminFirma, frage } from "./server";

type Werte = { sprachminuten: string; ki_aufrufe: string; kosten: string };

/** Aus den Feldern wird, was der Server erwartet: leere Felder heißen „keine Grenze“, die Kosten gehen als Cent hinüber. */
export function alsGrenzen(w: Werte): { sprachminuten: number | null; ki_aufrufe: number | null; kosten_cent: number | null } {
  const zahl = (text: string, mal = 1) => (text.trim() === "" ? null : Math.round(Number(text.replace(",", ".")) * mal));
  return { sprachminuten: zahl(w.sprachminuten), ki_aufrufe: zahl(w.ki_aufrufe), kosten_cent: zahl(w.kosten, 100) };
}

/** Die Grenzen einer Firma für den Monat ändern. Ein leeres Feld heißt: keine Grenze. */
export function Grenzen({ schluessel, firma, geaendert }: { schluessel: string; firma: AdminFirma; geaendert: () => void }) {
  const v = firma.verbrauch;
  const [w, setW] = useState<Werte>({ sprachminuten: v.sprachminuten.grenze?.toString() ?? "", ki_aufrufe: v.ki_aufrufe.grenze?.toString() ?? "",
    kosten: v.kosten_cent.grenze === null ? "" : (v.kosten_cent.grenze / 100).toString() });
  const [meldung, setMeldung] = useState("");
  const grenzen = alsGrenzen(w);
  const gueltig = Object.values(grenzen).every((zahl) => zahl === null || (Number.isFinite(zahl) && zahl >= 0));

  async function speichere() {
    setMeldung("");
    try {
      await frage(`/admin/firmen/${firma.id}/grenzen`, { methode: "POST", daten: grenzen, schluessel });
      setMeldung("Gespeichert. Gilt sofort.");
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
    geaendert();
  }

  const feld = (name: keyof Werte, titel: string) => (
    <label className="spalte eng"><span className="leise">{titel}</span>
      <input inputMode="decimal" value={w[name]} placeholder="keine Grenze" onChange={(e) => setW({ ...w, [name]: e.target.value })} /></label>
  );
  return (
    <details className="frueher">
      <summary>Grenzen für den Monat ändern</summary>
      <div className="spalte eng">
        {feld("sprachminuten", "Sprechminuten")}{feld("ki_aufrufe", "KI-Aufrufe")}{feld("kosten", "Kosten in Dollar")}
        <span className="leise">Ein leeres Feld heißt: keine Grenze. Der Verbrauch des laufenden Monats bleibt stehen.</span>
        <button type="button" disabled={!gueltig} onClick={() => void speichere()}>Grenzen speichern</button>
        {meldung && <span className="leise" role="status">{meldung}</span>}
      </div>
    </details>
  );
}
