import { useCallback, useEffect, useState } from "react";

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
import { Leads } from "./Leads";
import { Mithoeren, type Quelle } from "./Mithoeren";
import { Mehr } from "./Mehr";
import { liesSchluessel, merkeSchluessel } from "./merker";
import { Sprache } from "./Sprache";
import { Testsaetze } from "./Testsaetze";
import { Seitenleiste, useBreit, type Ort } from "./Rahmen";
import { uebergang } from "./uebergang";
import { useLage } from "./wartet";

/** Was über den Reitern liegt. Am Mac erscheint es im Gerüst mit Seitenleiste, am Handy füllt es den Bildschirm. */
type Vorn = null | "saetze" | "anbindungen" | "angebote" | "leads" | { mithoeren: Quelle } | { meeting: string | null };
/** Das Gespräch. Am Mac liegt es rechts als Seitenfenster und bleibt offen, während man links weiterklickt. */
type Gespraech = null | { modus: "gespraech" | "kennenlernen" | "nacherzaehlen"; frage?: string; nr: number };

const RUECKKEHR: Record<string, Record<string, string>> = {
  outlook: {
    verbunden: "Dein Postfach ist verbunden. Ich lese jetzt die Mails der letzten 14 Tage. Das dauert ein, zwei Minuten.",
    abgebrochen: "Du hast die Anmeldung bei Microsoft abgebrochen. Es wurde nichts verbunden.",
    fehler: "Das Verbinden hat nicht geklappt. Versuch es bitte noch einmal.",
  },
  google_kalender: {
    verbunden: "Dein Google Kalender ist verbunden. Ich hole jetzt deine Termine der nächsten zwei Wochen.",
    abgebrochen: "Du hast die Anmeldung bei Google abgebrochen. Es wurde nichts verbunden.",
    fehler: "Das Verbinden mit Google hat nicht geklappt. Versuch es bitte noch einmal.",
  },
};

/** Kommt jemand von der Anmeldung bei Microsoft oder Google zurück, steht das Ergebnis in der Adresse. Sie wird danach aufgeräumt. */
function liesRueckkehr(aufraeumen = true): string {
  const werte = new URLSearchParams(window.location.search);
  const texte = RUECKKEHR[werte.get("anbindung") ?? ""];
  if (!texte) return "";
  if (aufraeumen) window.history.replaceState(null, "", window.location.pathname);
  return texte[werte.get("ergebnis") ?? ""] ?? "";
}

const REITER: Reiter[] = ["heute", "aufgaben", "agenten", "gedaechtnis", "mehr"];

/** Wohin eine Mitteilung oder ein Punkt im Briefing führt: ein Reiter oder eine Seite davor. */
export function ort(ziel: string): { reiter: Reiter } | { vorn: "angebote" | "anbindungen" | "leads" } {
  if (ziel === "angebote" || ziel === "anbindungen" || ziel === "leads") return { vorn: ziel };
  return { reiter: (REITER as string[]).includes(ziel) ? (ziel as Reiter) : "heute" };
}

/** Kommt jemand über eine Mitteilung, steht das Ziel in der Adresse. Sie wird danach aufgeräumt. */
function liesZiel(): string | null {
  const ziel = new URLSearchParams(window.location.search).get("ziel");
  if (ziel) window.history.replaceState(null, "", window.location.pathname);
  return ziel;
}

export function App() {
  const [schluessel, setSchluessel] = useState<string | null>(() => liesSchluessel());
  const [admin, setAdmin] = useState<string | null>(() => liesSchluessel("admin"));
  const [hinweis, setHinweis] = useState("");
  const [reiter, setReiter] = useState<Reiter>("heute");
  const [vorn, setVorn] = useState<Vorn>(() => (liesRueckkehr(false) ? "anbindungen" : null));
  const [gespraech, setGespraech] = useState<Gespraech>(null);
  const breit = useBreit();
  const [bekannteMeetings, setBekannteMeetings] = useState<string[]>([]);
  const [rueckkehr] = useState(() => liesRueckkehr());

  const lage = useLage(schluessel, `${reiter}/${typeof vorn === "string" ? vorn : vorn ? "offen" : ""}/${gespraech?.nr ?? ""}`);

  const zeige = useCallback((neu: Reiter) => uebergang(() => { setReiter(neu); setVorn(null); }), []);
  const oeffne = useCallback((neu: Vorn) => uebergang(() => setVorn(neu)), []);
  const gehe = useCallback((ziel: string) => {
    const wohin = ort(ziel);
    if ("vorn" in wohin) oeffne(wohin.vorn);
    else zeige(wohin.reiter);
  }, [oeffne, zeige]);
  // Ein Tipp auf eine Mitteilung: entweder kam Obtru frisch mit ?ziel=…, oder das offene Fenster bekommt eine Nachricht.
  useEffect(() => {
    const ziel = liesZiel();
    if (ziel) gehe(ziel);
    const beiNachricht = (e: MessageEvent) => { if (e.data?.art === "ziel") gehe(String(e.data.ziel)); };
    navigator.serviceWorker?.addEventListener("message", beiNachricht);
    return () => navigator.serviceWorker?.removeEventListener("message", beiNachricht);
  }, [gehe]);
  const rede = useCallback((modus: NonNullable<Gespraech>["modus"], frage?: string) =>
    uebergang(() => setGespraech({ modus, frage, nr: Date.now() })), []);
  const schliesse = useCallback((danach?: () => void) => uebergang(() => { setGespraech(null); danach?.(); }), []);

  const abgemeldet = useCallback((grund?: string) => {
    merkeSchluessel(null);
    merkeSchluessel(null, "admin");
    uebergang(() => {
      setSchluessel(null);
      setAdmin(null);
      setReiter("heute");
      setVorn(null);
      setGespraech(null);
      setHinweis(grund && !grund.startsWith("Nicht ") ? grund : "");
    });
  }, []);

  if (admin) return <Admin schluessel={admin} abgemeldet={abgemeldet} />;
  if (schluessel) {
    const sprechen = (frage?: string) => rede("gespraech", frage);
    // Am Handy schließt das Gespräch, wenn die Mails erscheinen. Am Mac bleibt es rechts offen.
    const zuAngebotenAusGespraech = () => (breit ? oeffne("angebote") : schliesse(() => setVorn("angebote")));
    const gespraechSeite = gespraech && (
      <Sprache key={gespraech.nr} schluessel={schluessel} seitlich={breit} ersteFrage={gespraech.frage}
        modus={gespraech.modus} zuAngeboten={gespraech.modus === "gespraech" ? zuAngebotenAusGespraech : undefined}
        // Das Kennenlernen führt zurück ins Gedächtnis, wo das Gelernte erscheint; das Nacherzählen zum Ergebnis, das gerade sortiert wird.
        zurueck={() => schliesse(gespraech.modus === "kennenlernen" ? () => { setReiter("gedaechtnis"); setVorn(null); }
          : gespraech.modus === "nacherzaehlen" ? () => setVorn({ meeting: null }) : undefined)} />
    );
    if (gespraechSeite && !breit) return gespraechSeite;

    let vornSeite = null;
    if (vorn === "saetze") vornSeite = <Testsaetze schluessel={schluessel} zurueck={() => oeffne(null)} />;
    else if (vorn === "angebote") vornSeite = <Angebote schluessel={schluessel} zurueck={() => oeffne(null)} />;
    else if (vorn === "leads") vornSeite = <Leads schluessel={schluessel} zurueck={() => oeffne(null)} sprechen={() => sprechen()} />;
    else if (vorn === "anbindungen") vornSeite = <Anbindungen schluessel={schluessel} zurueck={() => oeffne(null)} hinweis={rueckkehr} />;
    else if (vorn !== null && "mithoeren" in vorn) {
      vornSeite = <Mithoeren schluessel={schluessel} quelle={vorn.mithoeren} zurueck={() => zeige("heute")} fertig={(id) => oeffne({ meeting: id })} />;
    } else if (vorn !== null) {
      vornSeite = <Meeting key={vorn.meeting ?? "neu"} schluessel={schluessel} id={vorn.meeting} bekannt={bekannteMeetings}
        zurueck={() => zeige("heute")} zuAufgaben={() => zeige("aufgaben")} />;
    }
    const seite = vornSeite ?? (
      <>
        {reiter === "heute" && <Heute schluessel={schluessel} abgemeldet={abgemeldet} sprechen={sprechen} wartet={lage.wartet} geaendert={lage.neu}
          zuAufgaben={() => zeige("aufgaben")} zumGedaechtnis={() => zeige("gedaechtnis")}
          nacherzaehlen={(bekannt) => { setBekannteMeetings(bekannt); rede("nacherzaehlen"); }} zumMeeting={(id) => oeffne({ meeting: id })} mithoeren={(quelle) => oeffne({ mithoeren: quelle })}
          zuAngeboten={() => oeffne("angebote")} zuAgenten={() => zeige("agenten")} gehe={gehe} />}
        {reiter === "aufgaben" && <Aufgaben schluessel={schluessel} sprechen={() => sprechen()} />}
        {reiter === "gedaechtnis" && <Gedaechtnis schluessel={schluessel} kennenlernen={() => rede("kennenlernen")} sprechen={() => sprechen()} />}
        {reiter === "agenten" && <Agenten schluessel={schluessel} />}
        {reiter === "mehr" && <Mehr schluessel={schluessel} abgemeldet={abgemeldet} zuSaetzen={() => oeffne("saetze")} zuAnbindungen={() => oeffne("anbindungen")}
          zuAngeboten={() => oeffne("angebote")} zuLeads={() => oeffne("leads")} zumGedaechtnis={() => zeige("gedaechtnis")} />}
      </>
    );

    if (!breit) {
      return (
        <>
          {seite}
          {!vornSeite && <Leiste reiter={reiter} waehle={zeige} sprechen={() => sprechen()} zahl={{ heute: lage.wartet }} arbeitet={lage.arbeitet} />}
        </>
      );
    }
    const ort: Ort | null = vorn === "angebote" || vorn === "anbindungen" || vorn === "leads" ? vorn : vorn === null ? reiter : null;
    return (
      <div className="rahmen">
        <Seitenleiste schluessel={schluessel} ort={ort} wartet={lage.wartet} spricht={Boolean(gespraech)}
          sprechen={() => (gespraech ? schliesse() : sprechen())}
          gehe={(ziel) => (ziel === "angebote" || ziel === "anbindungen" || ziel === "leads" ? oeffne(ziel) : zeige(ziel))} />
        <div className="rahmen-inhalt">{seite}</div>
        {gespraechSeite && <aside className="seitenfenster" aria-label="Gespräch mit Obtru">{gespraechSeite}</aside>}
      </div>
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
