import { useCallback, useEffect, useState } from "react";

import { frage } from "./server";
import { vorKurzem } from "./texte";

type Haendler = {
  id: string; name: string; marken: string[]; max_km: number | null; max_jahre: number | null; emails: string[]; ansprechpartner: string; gelesen_am: string;
};
type Einstellungen = { haendler_ansicht: string; haendler_adresse: string; crm_bcc: string; unterschrift: string; haendler_gelesen_am: string | null };
type Stand = { haendler: Haendler[]; stand: { zustand: "laeuft" | "fertig" | "fehler"; schritt: string } | null; einstellungen: Einstellungen };

/** Lädt die Händler und den Stand des Lesens; solange gelesen wird, alle drei Sekunden neu. */
function useHaendler(schluessel: string) {
  const [stand, setStand] = useState<Stand | null>(null);
  const lade = useCallback(() => { frage<Stand>("/angebote/haendler", { schluessel }).then(setStand, () => undefined); }, [schluessel]);
  useEffect(lade, [lade]);
  const laeuft = stand?.stand?.zustand === "laeuft";
  useEffect(() => {
    if (!laeuft) return undefined;
    const uhr = window.setInterval(lade, 3000);
    return () => window.clearInterval(uhr);
  }, [laeuft, lade]);
  return { stand, lade, laeuft };
}

/** Was ein Händler kauft, in einer Zeile: „Opel, Peugeot · bis 50.000 km · höchstens 3 Jahre“. */
export function suchprofil(h: Pick<Haendler, "marken" | "max_km" | "max_jahre">): string {
  return [h.marken.join(", ") || "keine Marken", h.max_km ? `bis ${h.max_km.toLocaleString("de-DE")} km` : "",
    h.max_jahre ? `höchstens ${h.max_jahre} Jahre` : ""].filter(Boolean).join(" · ");
}

/** Die Händler aus HubSpot: wer was kauft und wie man ihn erreicht. */
export function HaendlerListe({ schluessel, zuEinstellungen }: { schluessel: string; zuEinstellungen: () => void }) {
  const { stand, lade, laeuft } = useHaendler(schluessel);
  const [meldung, setMeldung] = useState("");
  const [suche, setSuche] = useState("");
  if (!stand) return null;
  const eingestellt = Boolean(stand.einstellungen.haendler_ansicht || stand.einstellungen.haendler_adresse);
  const mitMail = stand.haendler.filter((h) => h.emails.length > 0).length;
  const gefiltert = stand.haendler.filter((h) => !suche.trim() || `${h.name} ${h.ansprechpartner} ${h.marken.join(" ")}`.toLowerCase()
    .includes(suche.trim().toLowerCase()));
  return (
    <section className="karte spalte">
      <span className="leise">{stand.haendler.length} Händler · {mitMail} mit E-Mail-Adresse
        {stand.einstellungen.haendler_gelesen_am ? ` · gelesen ${vorKurzem(stand.einstellungen.haendler_gelesen_am)}` : ""}</span>
      {!eingestellt && <button className="schlicht links" type="button" onClick={zuEinstellungen}>Erst eintragen, in welcher Ansicht die Händler stehen</button>}
      <button className="haupt breit" type="button" disabled={laeuft || !eingestellt} onClick={() => {
        setMeldung("");
        frage("/angebote/haendler/lesen", { methode: "POST", schluessel }).then(lade, (grund: Error) => setMeldung(grund.message));
      }}>{laeuft ? "Lese gerade …" : "Händler jetzt neu lesen"}</button>
      {stand.stand && <span className={stand.stand.zustand === "fehler" ? "fehler" : "leise"} role="status">
        {laeuft && <span className="punkt an" />} {stand.stand.schritt}</span>}
      {meldung && <span className="fehler" role="alert">{meldung}</span>}
      {stand.haendler.length > 0 && (
        <>
          <input value={suche} aria-label="Händler suchen" placeholder="Suchen: Name, Ansprechpartner oder Marke" onChange={(e) => setSuche(e.target.value)} />
          <div className="mailliste">
            {gefiltert.map((h) => (
              <div className="mailzeile" key={h.id}>
                <div className="mailzeilenkopf statisch">
                  <span className="mailwer">
                    <strong>{h.name}</strong>
                    <span className="leise">{suchprofil(h)}</span>
                    <span className="leise">{h.emails[0] ? `${h.ansprechpartner ? `${h.ansprechpartner} · ` : ""}${h.emails[0]}` : "Keine E-Mail-Adresse im Deal"}</span>
                  </span>
                </div>
              </div>
            ))}
          </div>
        </>
      )}
    </section>
  );
}

/** Einmal einstellen: welche Ansicht in HubSpot, die BCC-Adresse und die Unterschrift. */
export function HaendlerEinstellungen({ schluessel }: { schluessel: string }) {
  const { stand } = useHaendler(schluessel);
  const [eingabe, setEingabe] = useState<Pick<Einstellungen, "haendler_ansicht" | "haendler_adresse" | "crm_bcc" | "unterschrift"> | null>(null);
  const [meldung, setMeldung] = useState("");
  useEffect(() => {
    if (stand && !eingabe) setEingabe({ haendler_ansicht: stand.einstellungen.haendler_ansicht, haendler_adresse: stand.einstellungen.haendler_adresse,
      crm_bcc: stand.einstellungen.crm_bcc, unterschrift: stand.einstellungen.unterschrift });
  }, [stand, eingabe]);
  if (!eingabe) return null;
  return (
    <form className="spalte eng" onSubmit={(e) => {
      e.preventDefault();
      setMeldung("");
      frage("/angebote/haendler/einstellungen", { methode: "PUT", daten: eingabe, schluessel }).then(() => setMeldung("Gespeichert."),
        (grund: Error) => setMeldung(grund.message));
    }}>
      <label>Ansicht in den HubSpot-Deals, in der die Händler stehen<input value={eingabe.haendler_ansicht} placeholder="zum Beispiel Buynow - Omar"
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
      <button type="submit">Speichern</button>
      {meldung && <span className="leise" role="status">{meldung}</span>}
    </form>
  );
}
