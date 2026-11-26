import { useCallback, useState } from "react";

import { Admin } from "./Admin";
import { Anmeldung } from "./Anmeldung";
import { Gedaechtnis } from "./Gedaechtnis";
import { liesSchluessel, merkeSchluessel } from "./merker";
import { Sprache } from "./Sprache";
import { Start } from "./Start";
import { Testsaetze } from "./Testsaetze";
import { uebergang } from "./uebergang";

type Ansicht = "start" | "sprache" | "kennenlernen" | "firmengespraech" | "gedaechtnis" | "saetze";

export function App() {
  const [schluessel, setSchluessel] = useState<string | null>(() => liesSchluessel());
  const [admin, setAdmin] = useState<string | null>(() => liesSchluessel("admin"));
  const [hinweis, setHinweis] = useState("");
  const [ansicht, setAnsicht] = useState<Ansicht>("start");

  const zeige = useCallback((neu: Ansicht) => uebergang(() => setAnsicht(neu)), []);

  const abgemeldet = useCallback((grund?: string) => {
    merkeSchluessel(null);
    merkeSchluessel(null, "admin");
    uebergang(() => {
      setSchluessel(null);
      setAdmin(null);
      setAnsicht("start");
      setHinweis(grund && !grund.startsWith("Nicht ") ? grund : "");
    });
  }, []);

  if (admin) return <Admin schluessel={admin} abgemeldet={abgemeldet} />;
  if (schluessel) {
    if (ansicht === "saetze") return <Testsaetze schluessel={schluessel} zurueck={() => zeige("start")} />;
    if (ansicht === "sprache") return <Sprache schluessel={schluessel} zurueck={() => zeige("start")} />;
    // Aus dem Gedächtnis heraus gestartete Gespräche führen dorthin zurück, wo das Gelernte erscheint.
    if (ansicht === "kennenlernen") return <Sprache schluessel={schluessel} modus="kennenlernen" zurueck={() => zeige("gedaechtnis")} />;
    if (ansicht === "firmengespraech") return <Sprache schluessel={schluessel} zurueck={() => zeige("gedaechtnis")} />;
    if (ansicht === "gedaechtnis") {
      return <Gedaechtnis schluessel={schluessel} zurueck={() => zeige("start")}
        kennenlernen={() => zeige("kennenlernen")} sprechen={() => zeige("firmengespraech")} />;
    }
    return <Start schluessel={schluessel} abgemeldet={abgemeldet} zurSprache={() => zeige("sprache")}
      zuSaetzen={() => zeige("saetze")} zumGedaechtnis={() => zeige("gedaechtnis")} />;
  }

  return (
    <>
      {hinweis && <p className="banner" role="alert">{hinweis}</p>}
      <Anmeldung
        fertig={(ergebnis) => {
          merkeSchluessel(ergebnis.schluessel);
          uebergang(() => {
            setHinweis("");
            setSchluessel(ergebnis.schluessel);
          });
        }}
        alsAdmin={(neu) => {
          merkeSchluessel(neu, "admin");
          uebergang(() => {
            setHinweis("");
            setAdmin(neu);
          });
        }}
      />
    </>
  );
}
