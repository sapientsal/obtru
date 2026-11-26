import { useCallback, useState } from "react";

import { Admin } from "./Admin";
import { Anmeldung } from "./Anmeldung";
import { Aufgaben } from "./Aufgaben";
import { Gedaechtnis } from "./Gedaechtnis";
import { Heute } from "./Heute";
import { Leiste, type Reiter } from "./Leiste";
import { Mehr } from "./Mehr";
import { liesSchluessel, merkeSchluessel } from "./merker";
import { Sprache } from "./Sprache";
import { Testsaetze } from "./Testsaetze";
import { uebergang } from "./uebergang";

/** Was über den Reitern liegt: ein Gespräch oder die Testsätze. */
type Vorn = null | "sprache" | "kennenlernen" | "saetze";

export function App() {
  const [schluessel, setSchluessel] = useState<string | null>(() => liesSchluessel());
  const [admin, setAdmin] = useState<string | null>(() => liesSchluessel("admin"));
  const [hinweis, setHinweis] = useState("");
  const [reiter, setReiter] = useState<Reiter>("heute");
  const [vorn, setVorn] = useState<Vorn>(null);

  const zeige = useCallback((neu: Reiter) => uebergang(() => { setReiter(neu); setVorn(null); }), []);
  const oeffne = useCallback((neu: Vorn) => uebergang(() => setVorn(neu)), []);

  const abgemeldet = useCallback((grund?: string) => {
    merkeSchluessel(null);
    merkeSchluessel(null, "admin");
    uebergang(() => {
      setSchluessel(null);
      setAdmin(null);
      setReiter("heute");
      setVorn(null);
      setHinweis(grund && !grund.startsWith("Nicht ") ? grund : "");
    });
  }, []);

  if (admin) return <Admin schluessel={admin} abgemeldet={abgemeldet} />;
  if (schluessel) {
    const sprechen = () => oeffne("sprache");
    if (vorn === "saetze") return <Testsaetze schluessel={schluessel} zurueck={() => oeffne(null)} />;
    if (vorn === "sprache") return <Sprache schluessel={schluessel} zurueck={() => oeffne(null)} />;
    // Das Kennenlernen führt zurück ins Gedächtnis, wo das Gelernte erscheint.
    if (vorn === "kennenlernen") return <Sprache schluessel={schluessel} modus="kennenlernen" zurueck={() => zeige("gedaechtnis")} />;
    return (
      <>
        {reiter === "heute" && <Heute schluessel={schluessel} abgemeldet={abgemeldet} sprechen={sprechen}
          zuAufgaben={() => zeige("aufgaben")} zumGedaechtnis={() => zeige("gedaechtnis")} />}
        {reiter === "aufgaben" && <Aufgaben schluessel={schluessel} sprechen={sprechen} />}
        {reiter === "gedaechtnis" && <Gedaechtnis schluessel={schluessel} kennenlernen={() => oeffne("kennenlernen")} sprechen={sprechen} />}
        {reiter === "mehr" && <Mehr schluessel={schluessel} abgemeldet={abgemeldet} zuSaetzen={() => oeffne("saetze")} />}
        <Leiste reiter={reiter} waehle={zeige} sprechen={sprechen} />
      </>
    );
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
