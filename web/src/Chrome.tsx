import { useCallback, useEffect, useState } from "react";

import { type Aufgabe, ChromeAufgabe } from "./ChromeAufgabe";
import { frage } from "./server";
import { vorKurzem } from "./texte";

type Geraet = { id: string; name: string; gekoppelt_am: string; zuletzt_gesehen_am: string | null };
type Stand = { geraete: Geraet[]; verbunden: boolean; wartet: number; aufgabe: Aufgabe | null; allein: string[] };

/** In einem Satz, wie es um die Verbindung zu Chrome steht. */
export function chromeStand(installiert: boolean, stand: Pick<Stand, "geraete" | "verbunden"> | null): string {
  if (stand?.verbunden) return "Verbunden. Obtru arbeitet in der Tab-Gruppe „Obtru“, nur mit deiner Erlaubnis.";
  if (stand?.geraete.length) return "Gekoppelt, aber Chrome ist gerade nicht verbunden. Aufträge warten, bis Chrome offen ist.";
  return installiert ? "Die Erweiterung ist da. Ein Tipp verbindet sie mit deinem Konto." : "Die Erweiterung ist in diesem Browser noch nicht eingerichtet.";
}

/** Was nach einem Lese-Versuch auf der Karte steht. */
export function leseMeldung(antwort: { stand: string; antwort?: string }): string {
  if (antwort.stand === "gelesen") return antwort.antwort ?? "Gelesen.";
  if (antwort.stand === "abgelehnt") return "Ohne deine Erlaubnis liest Obtru diese Website nicht.";
  if (antwort.stand === "keine_seite") return "Im Obtru-Tab ist keine Seite offen. Gib oben eine Adresse ein.";
  if (antwort.stand === "getrennt") return "Chrome ist gerade nicht verbunden.";
  if (antwort.stand === "gestoppt") return "Angehalten.";
  if (antwort.stand === "leer") return antwort.antwort ?? "Die Seite zeigt keinen lesbaren Text.";
  return "Die Seite ließ sich nicht lesen.";
}

/** Fragt die Erweiterung über die Seite, ob sie da ist, und schickt ihr Nachrichten. Sie antwortet nur auf der Obtru-App. */
function useErweiterung(beiAntwort: (art: string, text?: string) => void) {
  const [installiert, setInstalliert] = useState(false);
  useEffect(() => {
    const hoere = (e: MessageEvent) => {
      if (e.source !== window || e.origin !== window.location.origin || e.data?.quelle !== "obtru-erweiterung") return;
      if (e.data.art === "da") setInstalliert(true);
      else beiAntwort(String(e.data.art), e.data.text);
    };
    window.addEventListener("message", hoere);
    window.postMessage({ quelle: "obtru-app", art: "da?" }, window.location.origin);
    return () => window.removeEventListener("message", hoere);
  }, [beiAntwort]);
  return installiert;
}

/** Obtru für Chrome: Erweiterung koppeln, Stand sehen, trennen, eine Seite zur Probe öffnen. */
export function Chrome({ schluessel }: { schluessel: string }) {
  const [stand, setStand] = useState<Stand | null>(null);
  const [meldung, setMeldung] = useState("");
  const [adresse, setAdresse] = useState("");
  const lade = useCallback(() => frage<Stand>("/erweiterung", { schluessel }).then(setStand, () => undefined), [schluessel]);
  useEffect(() => {
    void lade();
    const uhr = window.setInterval(() => void lade(), 5000);
    return () => window.clearInterval(uhr);
  }, [lade]);
  const beiAntwort = useCallback((art: string, text?: string) => {
    setMeldung(art === "gekoppelt" ? "Verbunden." : text ?? "Das hat nicht geklappt");
    window.setTimeout(() => void lade(), 800);
  }, [lade]);
  const installiert = useErweiterung(beiAntwort);

  async function tue(ablauf: () => Promise<string>) {
    setMeldung("");
    try {
      setMeldung(await ablauf());
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
    void lade();
  }
  const kopple = () => tue(async () => {
    const { code } = await frage<{ code: string }>("/erweiterung/kopplung", { methode: "POST", schluessel });
    window.postMessage({ quelle: "obtru-app", art: "koppeln", code }, window.location.origin);
    return "Verbinde …";
  });
  const oeffne = () => tue(async () => {
    const antwort = await frage<{ stand: string }>("/erweiterung/oeffnen", { methode: "POST", daten: { adresse }, schluessel });
    return antwort.stand === "geoeffnet" ? "Geöffnet." : antwort.stand === "wartet" ? "Chrome ist nicht verbunden. Die Seite geht auf, sobald er offen ist." : "Chrome konnte die Seite nicht öffnen.";
  });

  const lies = () => tue(async () => {
    setMeldung("Lese … Fragt Chrome nach der Erlaubnis, antworte dort.");
    const antwort = await frage<{ stand: string; antwort?: string }>("/erweiterung/lesen", { methode: "POST", daten: { adresse: adresse.trim() }, schluessel });
    return leseMeldung(antwort);
  });

  const gekoppelt = Boolean(stand?.geraete.length);
  return (
    <section className="spalte eng">
      <h2 className="etikett">OBTRU FÜR CHROME</h2>
      <div className="karte">
        <div className="kartenkopf"><span>Im eigenen Chrome lesen und erledigen</span>
          <span className={`chip ${stand?.verbunden ? "gruen" : "grau"}`}>{stand?.verbunden ? "verbunden" : gekoppelt ? "wartet auf Chrome" : "nicht verbunden"}</span></div>
        <span className="leise">{chromeStand(installiert, stand)}</span>
        {stand?.aufgabe && <ChromeAufgabe aufgabe={stand.aufgabe} schluessel={schluessel} danach={() => void lade()} />}
        <span className="leise">Sag im Gespräch „Öffne Porsche“, dann geht die Seite in einem eigenen Tab auf. Frag danach „Was steht da?“ oder „Was kostet der 911 dort?“, dann liest Obtru sie. Sag „Such mir auf Airbnb eine Wohnung in Hamburg“, dann erledigt er das dort: Er zeigt erst seinen Plan und fragt vor allem, was etwas abschickt. Alles dazu steht in der Seitenleiste von Chrome (Symbol der Erweiterung, „Seitenleiste öffnen“). Vor dem ersten Lesen einer Website fragt Chrome dich um Erlaubnis. Deine anderen Tabs fasst Obtru nicht an.</span>
        {!installiert && !stand?.verbunden && (
          <details className="leise">
            <summary>So richtest du die Erweiterung ein</summary>
            Öffne in Chrome die Adresse chrome://extensions, schalte oben rechts den Entwicklermodus ein, tipp auf „Entpackte Erweiterung laden“
            und wähle den Ordner „chrome“ von Obtru. Lade danach diese Seite neu. Später gibt es die Erweiterung mit einem Klick im Chrome-Store.
          </details>
        )}
        {installiert && !stand?.verbunden && <button className="haupt klein" type="button" onClick={() => void kopple()}>{gekoppelt ? "Neu verbinden" : "Chrome verbinden"}</button>}
        {gekoppelt && (
          <form className="spalte eng" onSubmit={(e) => { e.preventDefault(); void oeffne(); }}>
            <input value={adresse} placeholder="porsche.com" aria-label="Seite zur Probe öffnen" onChange={(e) => setAdresse(e.target.value)} />
            <div className="knopfreihe zwei">
              <button type="submit" disabled={adresse.trim().length < 3}>Öffnen</button>
              <button type="button" disabled={!stand?.verbunden} onClick={() => void lies()}>Lesen</button>
            </div>
          </form>
        )}
        {(stand?.geraete ?? []).map((g) => (
          <span className="leise" key={g.id}>{g.name} · zuletzt {g.zuletzt_gesehen_am ? vorKurzem(g.zuletzt_gesehen_am) : "noch nie"}{" "}
            <button className="schlicht" type="button" onClick={() => void tue(async () => {
              await frage(`/erweiterung/geraete/${g.id}`, { methode: "DELETE", schluessel });
              return "Getrennt.";
            })}>Trennen</button></span>
        ))}
        {(stand?.allein ?? []).map((bereich) => (
          <span className="leise" key={bereich}>Auf {bereich} arbeitet Obtru allein (außer bei Kaufen, Senden, Löschen).{" "}
            <button className="schlicht" type="button" onClick={() => void tue(async () => {
              await frage("/erweiterung/websites", { methode: "PUT", daten: { bereich, modus: "fragen" }, schluessel });
              return "Dort fragt Obtru wieder.";
            })}>Wieder fragen</button></span>
        ))}
        {meldung && <span className="leise" role="status">{meldung}</span>}
      </div>
    </section>
  );
}
