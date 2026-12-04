import { useCallback, useEffect, useState } from "react";

import { frage, holeAnsicht } from "./server";
import { vorWann } from "./texte";

export type Beleg = { id: string; name: string; typ: string; groesse: number; adresse: string; titel: string; erstellt_am: string };

/** Wie groß eine Datei ist, in Worten: „142 KB“ oder „1,3 MB“. */
export function groesseText(bytes: number): string {
  return bytes < 1024 * 1024 ? `${Math.max(1, Math.round(bytes / 1024))} KB` : `${(bytes / 1024 / 1024).toFixed(1).replace(".", ",")} MB`;
}

/** Belege, die Obtru im Chrome gesichert hat (Entscheidung 046): herunterladen oder löschen. Erscheint nur, wenn es welche gibt. */
export function Belege({ schluessel, takt }: { schluessel: string; takt?: unknown }) {
  const [liste, setListe] = useState<Beleg[]>([]);
  const [meldung, setMeldung] = useState("");
  const lade = useCallback(() => { frage<Beleg[]>("/erweiterung/dateien", { schluessel }).then(setListe, () => undefined); }, [schluessel]);
  useEffect(lade, [lade, takt]);

  async function lade_herunter(beleg: Beleg) {
    setMeldung("");
    try {
      const adresse = await holeAnsicht(`/erweiterung/dateien/${beleg.id}`, schluessel);
      const link = document.createElement("a");
      link.href = adresse;
      link.download = beleg.name;
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(adresse), 5000);
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
  }

  if (!liste.length) return null;
  return (
    <section className="karte spalte belege" aria-label="Belege aus dem Browser">
      <div className="kartenkopf"><span>Belege aus dem Browser</span><span className="leise">{liste.length}</span></div>
      {liste.slice(0, 12).map((beleg) => (
        <div className="belegzeile" key={beleg.id}>
          <button type="button" className="schlicht links" onClick={() => void lade_herunter(beleg)}>{beleg.name}</button>
          <span className="leise">{groesseText(beleg.groesse)} · {vorWann(beleg.erstellt_am)}</span>
          <button type="button" className="schlicht" aria-label={`${beleg.name} löschen`}
            onClick={() => void frage(`/erweiterung/dateien/${beleg.id}`, { methode: "DELETE", schluessel }).then(lade, lade)}>×</button>
        </div>
      ))}
      {liste.length > 12 && <span className="leise">und {liste.length - 12} weitere. Sie bleiben 30 Tage.</span>}
      {meldung && <span className="fehler" role="alert">{meldung}</span>}
    </section>
  );
}
