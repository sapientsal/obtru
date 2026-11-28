import { useCallback, useState } from "react";

import { Admin } from "./Admin";
import { Agenten } from "./Agenten";
import { Anmeldung } from "./Anmeldung";
import { Aufgaben } from "./Aufgaben";
import { Gedaechtnis } from "./Gedaechtnis";
import { Heute } from "./Heute";
import { Leiste, type Reiter } from "./Leiste";
import { Meeting } from "./Meeting";
import { Anbindungen } from "./Anbindungen";
import { Angebote } from "./Angebote";
import { Mithoeren, type Quelle } from "./Mithoeren";
import { Mehr } from "./Mehr";
import { liesSchluessel, merkeSchluessel } from "./merker";
import { Sprache } from "./Sprache";
import { Testsaetze } from "./Testsaetze";
import { uebergang } from "./uebergang";
import { useLage } from "./wartet";

/** Was über den Reitern liegt: ein Gespräch oder die Testsätze. */
type Vorn = null | "sprache" | { frage: string } | "kennenlernen" | "saetze" | "nacherzaehlen" | "anbindungen" | "angebote" | { mithoeren: Quelle } | { meeting: string | null };

const RUECKKEHR: Record<string, string> = {
  verbunden: "Dein Postfach ist verbunden. Ich lese jetzt die Mails der letzten 14 Tage. Das dauert ein, zwei Minuten.",
  abgebrochen: "Du hast die Anmeldung bei Microsoft abgebrochen. Es wurde nichts verbunden.",
  fehler: "Das Verbinden hat nicht geklappt. Versuch es bitte noch einmal.",
};

/** Kommt jemand von der Anmeldung bei Microsoft zurück, steht das Ergebnis in der Adresse. Sie wird danach aufgeräumt. */
function liesRueckkehr(aufraeumen = true): string {
  const werte = new URLSearchParams(window.location.search);
  if (werte.get("anbindung") !== "outlook") return "";
  if (aufraeumen) window.history.replaceState(null, "", window.location.pathname);
  return RUECKKEHR[werte.get("ergebnis") ?? ""] ?? "";
}

export function App() {
  const [schluessel, setSchluessel] = useState<string | null>(() => liesSchluessel());
  const [admin, setAdmin] = useState<string | null>(() => liesSchluessel("admin"));
  const [hinweis, setHinweis] = useState("");
  const [reiter, setReiter] = useState<Reiter>("heute");
  const [vorn, setVorn] = useState<Vorn>(() => (liesRueckkehr(false) ? "anbindungen" : null));
  const [bekannteMeetings, setBekannteMeetings] = useState<string[]>([]);
  const [rueckkehr] = useState(() => liesRueckkehr());

  const lage = useLage(schluessel, `${reiter}/${typeof vorn === "string" ? vorn : vorn ? "offen" : ""}`);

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
    const sprechen = (frage?: string) => oeffne(frage ? { frage } : "sprache");
    if (vorn !== null && typeof vorn === "object" && "frage" in vorn) {
      return <Sprache schluessel={schluessel} ersteFrage={vorn.frage} zurueck={() => oeffne(null)} zuAngeboten={() => oeffne("angebote")} />;
    }
    if (vorn === "saetze") return <Testsaetze schluessel={schluessel} zurueck={() => oeffne(null)} />;
    if (vorn === "sprache") return <Sprache schluessel={schluessel} zurueck={() => oeffne(null)} zuAngeboten={() => oeffne("angebote")} />;
    // Das Kennenlernen führt zurück ins Gedächtnis, wo das Gelernte erscheint.
    if (vorn === "kennenlernen") return <Sprache schluessel={schluessel} modus="kennenlernen" zurueck={() => zeige("gedaechtnis")} />;
    // Nach dem Nacherzählen geht es direkt zum Ergebnis, das gerade sortiert wird.
    if (vorn === "nacherzaehlen") return <Sprache schluessel={schluessel} modus="nacherzaehlen" zurueck={() => oeffne({ meeting: null })} />;
    if (vorn === "angebote") return <Angebote schluessel={schluessel} zurueck={() => oeffne(null)} />;
    if (vorn === "anbindungen") return <Anbindungen schluessel={schluessel} zurueck={() => oeffne(null)} hinweis={rueckkehr} />;
    if (vorn !== null && typeof vorn === "object" && "mithoeren" in vorn) {
      return <Mithoeren schluessel={schluessel} quelle={vorn.mithoeren} zurueck={() => zeige("heute")} fertig={(id) => oeffne({ meeting: id })} />;
    }
    if (vorn !== null && typeof vorn === "object") {
      return <Meeting key={vorn.meeting ?? "neu"} schluessel={schluessel} id={vorn.meeting} bekannt={bekannteMeetings}
        zurueck={() => zeige("heute")} zuAufgaben={() => zeige("aufgaben")} />;
    }
    return (
      <>
        {reiter === "heute" && <Heute schluessel={schluessel} abgemeldet={abgemeldet} sprechen={sprechen} wartet={lage.wartet} geaendert={lage.neu}
          zuAufgaben={() => zeige("aufgaben")} zumGedaechtnis={() => zeige("gedaechtnis")}
          nacherzaehlen={(bekannt) => { setBekannteMeetings(bekannt); oeffne("nacherzaehlen"); }} zumMeeting={(id) => oeffne({ meeting: id })} mithoeren={(quelle) => oeffne({ mithoeren: quelle })}
          zuAngeboten={() => oeffne("angebote")} zuAgenten={() => zeige("agenten")} />}
        {reiter === "aufgaben" && <Aufgaben schluessel={schluessel} sprechen={() => sprechen()} />}
        {reiter === "gedaechtnis" && <Gedaechtnis schluessel={schluessel} kennenlernen={() => oeffne("kennenlernen")} sprechen={() => sprechen()} />}
        {reiter === "agenten" && <Agenten schluessel={schluessel} />}
        {reiter === "mehr" && <Mehr schluessel={schluessel} abgemeldet={abgemeldet} zuSaetzen={() => oeffne("saetze")} zuAnbindungen={() => oeffne("anbindungen")}
          zuAngeboten={() => oeffne("angebote")} zumGedaechtnis={() => zeige("gedaechtnis")} />}
        <Leiste reiter={reiter} waehle={zeige} sprechen={() => sprechen()} zahl={{ heute: lage.wartet }} arbeitet={lage.arbeitet} />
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
