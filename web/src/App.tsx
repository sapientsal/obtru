import { useCallback, useState } from "react";

import { Admin } from "./Admin";
import { Anmeldung } from "./Anmeldung";
import { liesSchluessel, merkeSchluessel } from "./merker";
import { Start } from "./Start";

export function App() {
  const [schluessel, setSchluessel] = useState<string | null>(() => liesSchluessel());
  const [admin, setAdmin] = useState<string | null>(() => liesSchluessel("admin"));
  const [hinweis, setHinweis] = useState("");

  const abgemeldet = useCallback((grund?: string) => {
    merkeSchluessel(null);
    merkeSchluessel(null, "admin");
    setSchluessel(null);
    setAdmin(null);
    setHinweis(grund && !grund.startsWith("Nicht ") ? grund : "");
  }, []);

  if (admin) return <Admin schluessel={admin} abgemeldet={abgemeldet} />;
  if (schluessel) return <Start schluessel={schluessel} abgemeldet={abgemeldet} />;

  return (
    <>
      {hinweis && <p className="banner" role="alert">{hinweis}</p>}
      <Anmeldung
        fertig={(ergebnis) => {
          merkeSchluessel(ergebnis.schluessel);
          setHinweis("");
          setSchluessel(ergebnis.schluessel);
        }}
        alsAdmin={(neu) => {
          merkeSchluessel(neu, "admin");
          setHinweis("");
          setAdmin(neu);
        }}
      />
    </>
  );
}
