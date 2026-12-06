import { useCallback, useEffect, useState } from "react";

import { Chrome } from "./Chrome";
import { Gmail } from "./Gmail";
import { GoogleKalender } from "./GoogleKalender";
import { Portal } from "./Portal";
import { Postfach, type Verbindung } from "./Postfach";
import { frage } from "./server";
import { Signaturen } from "./Signaturen";
import { type Fach, WeiterePostfaecher } from "./WeiterePostfaecher";

type Anbindung = { id: string; bereich: string; name: string; beschreibung: string; gebaut: boolean; eingeschaltet: boolean; persoenlich: boolean };
type Stand = { anbindungen: Anbindung[]; darf_schalten: boolean; verbindungen: Record<string, Verbindung>; outlook_eingerichtet: boolean;
  google_eingerichtet: boolean; postfaecher?: Fach[]; hoechstens_postfaecher?: number };

const BEREICHE: Record<string, string> = { meeting: "MEETINGS", post: "MAILS UND KALENDER", portale: "PORTALE (ÜBER DEN BROWSER)" };

/** Was an Obtru angehängt ist. Die Leitung schaltet für die ganze Firma ein und aus. */
export function Anbindungen({ schluessel, zurueck, hinweis = "" }: { schluessel: string; zurueck: () => void; hinweis?: string }) {
  const [stand, setStand] = useState<Stand | null>(null);
  const [meldung, setMeldung] = useState("");

  const lade = useCallback(() => {
    frage<Stand>("/anbindungen", { schluessel }).then(setStand, (grund: Error) => setMeldung(grund.message));
  }, [schluessel]);
  useEffect(lade, [lade]);

  async function schalte(anbindung: Anbindung) {
    setMeldung("");
    try {
      await frage(`/anbindungen/${anbindung.id}`, { methode: "PUT", daten: { an: !anbindung.eingeschaltet }, schluessel });
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
    lade();
  }

  const bereiche = [...new Set((stand?.anbindungen ?? []).map((a) => a.bereich))];
  return (
    <main className="seite">
      <div className="kopfzeile">
        <span className="etikett">FÜR DIE GANZE FIRMA</span>
        <button className="schlicht nurhandy" type="button" onClick={zurueck}>ZURÜCK</button>
      </div>
      <h1 className="links">Anbindungen</h1>
      <p className="leise breit">{stand?.darf_schalten === false
        ? "Hier siehst du, was an Obtru angehängt ist. Ein- und ausschalten kann die Leitung."
        : "Was du hier einschaltest, steht allen in der Firma zur Verfügung."}</p>
      <Chrome schluessel={schluessel} />
      {hinweis && <p className="lernt" role="status">{hinweis}</p>}
      {meldung && <p className="fehler" role="alert">{meldung}</p>}
      {bereiche.map((bereich) => (
        <section className="spalte eng" key={bereich}>
          <h2 className="etikett">{BEREICHE[bereich] ?? bereich.toUpperCase()}</h2>
          {stand!.anbindungen.filter((a) => a.bereich === bereich).map((a) => (
            <div className={`karte anbindung ${a.gebaut ? "" : "spaeter"}`} key={a.id}>
              <div className="kartenkopf">
                <span>{a.name}</span>
                {a.gebaut ? (
                  <button className="schalter" type="button" role="switch" aria-checked={a.eingeschaltet} aria-label={`${a.name} ${a.eingeschaltet ? "ausschalten" : "einschalten"}`}
                    disabled={!stand!.darf_schalten} onClick={() => void schalte(a)}><span /></button>
                ) : <span className="marke">kommt später</span>}
              </div>
              <span className="leise">{a.beschreibung}</span>
              {a.persoenlich && a.eingeschaltet && a.id === "outlook" && (
                <Postfach schluessel={schluessel} verbindung={stand!.verbindungen.outlook} eingerichtet={stand!.outlook_eingerichtet} geaendert={lade} />
              )}
              {a.persoenlich && a.eingeschaltet && (a.id === "outlook" || a.id === "gmail") && (
                <WeiterePostfaecher schluessel={schluessel} dienst={a.id} faecher={stand!.postfaecher ?? []} hoechstens={stand!.hoechstens_postfaecher ?? 5} geaendert={lade} />
              )}
              {a.persoenlich && a.eingeschaltet && (a.id === "outlook" || a.id === "gmail") && <Signaturen schluessel={schluessel} dienst={a.id} />}
              {a.persoenlich && a.eingeschaltet && a.bereich === "portale" && <Portal schluessel={schluessel} adapter={a.id} />}
              {a.persoenlich && a.eingeschaltet && a.id === "google_kalender" && (
                <GoogleKalender schluessel={schluessel} verbindung={stand!.verbindungen.google_kalender} eingerichtet={stand!.google_eingerichtet} geaendert={lade} />
              )}
              {a.persoenlich && a.eingeschaltet && a.id === "gmail" && (
                <Gmail schluessel={schluessel} verbindung={stand!.verbindungen.gmail} geaendert={lade} />
              )}
            </div>
          ))}
        </section>
      ))}
    </main>
  );
}
