import { useCallback, useEffect, useState } from "react";

import { frage } from "./server";
import { vorKurzem } from "./texte";

type Haendler = {
  id: string; name: string; marken: string[]; max_km: number | null; max_jahre: number | null; emails: string[]; ansprechpartner: string; gelesen_am: string;
};
type Einstellungen = { haendler_ansicht: string; haendler_adresse: string; crm_bcc: string; unterschrift: string; haendler_gelesen_am: string | null };
type Stand = { haendler: Haendler[]; stand: { zustand: "laeuft" | "fertig" | "fehler"; schritt: string } | null; einstellungen: Einstellungen };

/** Wer was kauft: die Händler aus einer Ansicht im CRM, etwa „Buynow - Omar“ in den Deals von HubSpot. */
export function HaendlerAusDemCrm({ schluessel }: { schluessel: string }) {
  const [stand, setStand] = useState<Stand | null>(null);
  const [eingabe, setEingabe] = useState<Pick<Einstellungen, "haendler_ansicht" | "haendler_adresse" | "crm_bcc" | "unterschrift"> | null>(null);
  const [meldung, setMeldung] = useState("");
  const [offen, setOffen] = useState(false);

  const lade = useCallback(() => {
    frage<Stand>("/angebote/haendler", { schluessel }).then((neu) => {
      setStand(neu);
      setEingabe((alt) => alt ?? { haendler_ansicht: neu.einstellungen.haendler_ansicht, haendler_adresse: neu.einstellungen.haendler_adresse,
        crm_bcc: neu.einstellungen.crm_bcc, unterschrift: neu.einstellungen.unterschrift });
    }, () => undefined);
  }, [schluessel]);
  useEffect(lade, [lade]);
  const laeuft = stand?.stand?.zustand === "laeuft";
  useEffect(() => {
    if (!laeuft) return undefined;
    const uhr = window.setInterval(lade, 3000);
    return () => window.clearInterval(uhr);
  }, [laeuft, lade]);

  async function tue(arbeit: () => Promise<string>) {
    setMeldung("");
    try {
      setMeldung(await arbeit());
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
    lade();
  }

  if (!stand || !eingabe) return null;
  const mitMail = stand.haendler.filter((h) => h.emails.length > 0).length;
  return (
    <section className="karte spalte">
      <h2 className="etikett">HÄNDLER AUS HUBSPOT · {stand.haendler.length}</h2>
      <span className="leise">Ich lese die Ansicht in den Deals, über alle Seiten, und öffne jeden Deal für die E-Mail-Adresse. Das dauert einige
        Minuten und passiert jeden Morgen von selbst. In HubSpot ändere ich dabei nichts.</span>
      <form className="spalte eng" onSubmit={(e) => {
        e.preventDefault();
        void tue(async () => {
          await frage("/angebote/haendler/einstellungen", { methode: "PUT", daten: eingabe, schluessel });
          return "Gespeichert.";
        });
      }}>
        <label>Name der Ansicht in den Deals<input value={eingabe.haendler_ansicht} placeholder="zum Beispiel Buynow - Omar"
          onChange={(e) => setEingabe({ ...eingabe, haendler_ansicht: e.target.value })} /></label>
        <label>BCC-Adresse von HubSpot<input value={eingabe.crm_bcc} inputMode="email" placeholder="zum Beispiel 1234567@bcc.hubspot.com"
          onChange={(e) => setEingabe({ ...eingabe, crm_bcc: e.target.value })} /></label>
        <label>Deine Unterschrift unter den Mails<textarea rows={3} value={eingabe.unterschrift}
          placeholder={"zum Beispiel\nOmar Sadek\n2trde · Tel. 0170 …"} onChange={(e) => setEingabe({ ...eingabe, unterschrift: e.target.value })} /></label>
        <details className="leise">
          <summary>Findet Obtru die Deals nicht? Adresse selbst eintragen</summary>
          <input value={eingabe.haendler_adresse} inputMode="url" placeholder="https://app.hubspot.com/contacts/…"
            aria-label="Adresse der Deals-Seite" onChange={(e) => setEingabe({ ...eingabe, haendler_adresse: e.target.value })} />
        </details>
        <div className="knopfreihe zwei">
          <button type="submit">Speichern</button>
          <button className="haupt klein" type="button" disabled={laeuft || (!stand.einstellungen.haendler_ansicht && !stand.einstellungen.haendler_adresse)}
            onClick={() => void tue(async () => {
              await frage("/angebote/haendler/lesen", { methode: "POST", schluessel });
              return "";
            })}>{laeuft ? "Lese gerade …" : "Händler jetzt lesen"}</button>
        </div>
      </form>
      {stand.stand && <span className={stand.stand.zustand === "fehler" ? "fehler" : "leise"} role="status">
        {laeuft && <span className="punkt an" />} {stand.stand.schritt}</span>}
      {meldung && <span className="leise" role="status">{meldung}</span>}
      {stand.haendler.length > 0 && (
        <>
          <span className="leise">{mitMail} von {stand.haendler.length} mit E-Mail-Adresse
            {stand.einstellungen.haendler_gelesen_am ? ` · gelesen ${vorKurzem(stand.einstellungen.haendler_gelesen_am)}` : ""}</span>
          <button className="schlicht links" type="button" onClick={() => setOffen(!offen)}>{offen ? "ZUKLAPPEN" : "HÄNDLER ANSEHEN"}</button>
          {offen && (
            <div className="tabelle">
              <table>
                <thead><tr><th>Händler</th><th>Marken</th><th>max. km</th><th>max. Jahre</th><th>Ansprechpartner</th></tr></thead>
                <tbody>{stand.haendler.map((h) => (
                  <tr key={h.id}><td>{h.name}</td><td>{h.marken.join(", ") || "alle"}</td><td>{h.max_km?.toLocaleString("de-DE") ?? "–"}</td>
                    <td>{h.max_jahre ?? "–"}</td><td>{h.emails[0] ? (h.ansprechpartner || h.emails[0]) : "E-Mail fehlt"}</td></tr>
                ))}</tbody>
              </table>
            </div>
          )}
        </>
      )}
    </section>
  );
}
