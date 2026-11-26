import { useCallback, useState } from "react";

import { Anmeldung } from "./Anmeldung";
import { liesSchluessel, merkeSchluessel } from "./merker";
import { Start } from "./Start";

export function App() {
  const [schluessel, setSchluessel] = useState<string | null>(liesSchluessel);
  const [hinweis, setHinweis] = useState("");

  const abgemeldet = useCallback((grund?: string) => {
    merkeSchluessel(null);
    setSchluessel(null);
    setHinweis(grund && grund !== "Nicht angemeldet" ? grund : "");
  }, []);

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
      />
    </>
  );
}
