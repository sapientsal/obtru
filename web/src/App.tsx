import { useCallback, useState } from "react";

import { Admin } from "./Admin";
import { Anmeldung } from "./Anmeldung";
import { liesSchluessel, merkeSchluessel } from "./merker";
import { Sprache } from "./Sprache";
import { Start } from "./Start";
import { Testsaetze } from "./Testsaetze";
import { uebergang } from "./uebergang";

export function App() {
  const [schluessel, setSchluessel] = useState<string | null>(() => liesSchluessel());
  const [admin, setAdmin] = useState<string | null>(() => liesSchluessel("admin"));
  const [hinweis, setHinweis] = useState("");
  const [sprache, setSprache] = useState(false);
  const [saetze, setSaetze] = useState(false);

  const abgemeldet = useCallback((grund?: string) => {
    merkeSchluessel(null);
    merkeSchluessel(null, "admin");
    uebergang(() => {
      setSchluessel(null);
      setAdmin(null);
      setSprache(false);
      setSaetze(false);
      setHinweis(grund && !grund.startsWith("Nicht ") ? grund : "");
    });
  }, []);

  if (admin) return <Admin schluessel={admin} abgemeldet={abgemeldet} />;
  if (schluessel && saetze) return <Testsaetze schluessel={schluessel} zurueck={() => uebergang(() => setSaetze(false))} />;
  if (schluessel && sprache) return <Sprache schluessel={schluessel} zurueck={() => uebergang(() => setSprache(false))} />;
  if (schluessel) return <Start schluessel={schluessel} abgemeldet={abgemeldet} zurSprache={() => uebergang(() => setSprache(true))}
    zuSaetzen={() => uebergang(() => setSaetze(true))} />;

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
