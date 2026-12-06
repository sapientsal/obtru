import { useCallback, useEffect, useState } from "react";

import { LiveAnmeldung } from "./LiveAnmeldung";
import { frage, holeAnsicht } from "./server";
import { vorKurzem } from "./texte";

export type PortalStand = {
  id: string; name: string; beispiel: string; vorschlag?: string; startseite?: string; freigeschaltet: boolean; verbunden: boolean;
  email?: string; status?: string; fehler?: string; zuletzt_abgerufen_am?: string | null; seiten?: number;
  erkundung?: { zustand: "laeuft" | "fertig" | "fehler"; schritt: string; seiten: number; gefunden?: string[] } | null;
};
export type Anfrage = {
  id: string; portal: string; frage: string; status: "laeuft" | "fertig" | "fehler"; schritt: string; antwort: string; quelle: string;
  fehler: string; erstellt_am: string; bild?: boolean;
};
export type PortaleStand = { portale: PortalStand[]; anfragen: Anfrage[] };

/** Ein Portal unter Anbindungen: selbst anmelden, Stand ansehen, eine Probe-Frage stellen, abmelden. */
export function Portal({ schluessel, adapter }: { schluessel: string; adapter: string }) {
  const id = adapter.replace(/^portal_/, "");
  const [portal, setPortal] = useState<PortalStand | null>(null);
  const [adresse, setAdresse] = useState("");
  const [benutzer, setBenutzer] = useState("");
  const [passwort, setPasswort] = useState("");
  const [probe, setProbe] = useState("");
  const [neu, setNeu] = useState(false);
  const [sicher, setSicher] = useState(false);
  const [beschaeftigt, setBeschaeftigt] = useState("");
  const [meldung, setMeldung] = useState("");
  const [fehlbild, setFehlbild] = useState("");
  const [start, setStart] = useState<string | null>(null);
  const [laeuft, setLaeuft] = useState(false);
  const [art, setArt] = useState<"passwort" | "name_pin">(id === "crm" ? "name_pin" : "passwort");

  const lade = useCallback(() => {
    frage<PortaleStand>("/portale", { schluessel }).then((stand) => {
      const gefunden = stand.portale.find((p) => p.id === id) ?? null;
      setPortal(gefunden);
      if (gefunden?.vorschlag) setAdresse((alt) => alt || gefunden.vorschlag!);
    }, () => undefined);
  }, [schluessel, id]);
  useEffect(lade, [lade]);
  const lernt = portal?.erkundung?.zustand === "laeuft";
  useEffect(() => {
    if (!lernt) return;
    const takt = window.setInterval(lade, 2000);
    return () => window.clearInterval(takt);
  }, [lernt, lade]);

  async function tue(was: string, ablauf: () => Promise<string>) {
    setMeldung("");
    setBeschaeftigt(was);
    try {
      setMeldung(await ablauf());
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
    setBeschaeftigt("");
    lade();
  }

  const fertig = useCallback((ok: boolean, text: string) => {
    setLaeuft(false);
    setMeldung(text);
    if (ok) setNeu(false);
    else holeAnsicht(`/portale/${id}/fehlbild`, schluessel).then(setFehlbild, () => undefined);
    lade();
  }, [id, schluessel, lade]);

  const erkundungsfehler = portal?.erkundung?.zustand === "fehler";
  useEffect(() => {
    if (erkundungsfehler) holeAnsicht(`/portale/${id}/fehlbild`, schluessel).then(setFehlbild, () => undefined);
  }, [erkundungsfehler, id, schluessel]);

  if (!portal) return null;
  const name = portal.name;
  if (laeuft) return <LiveAnmeldung schluessel={schluessel} portalId={id} name={name} fertig={fertig} />;
  const anmelden = (
    <form className="portalanmeldung" onSubmit={(e) => {
      e.preventDefault();
      setFehlbild("");
      void tue("anmelden", async () => {
        await frage(`/portale/${id}/anmelden`, { methode: "POST", daten: { adresse, benutzer, passwort, art }, schluessel });
        setLaeuft(true);
        return "";
      }).finally(() => setPasswort(""));
    }}>
      <label>Adresse der Login-Seite<input value={adresse} inputMode="url" placeholder={portal.beispiel} required onChange={(e) => setAdresse(e.target.value)} /></label>
      <div className="knopfreihe zwei" role="radiogroup" aria-label="Wie meldest du dich an?">
        {(["passwort", "name_pin"] as const).map((wahl) => (
          <button key={wahl} type="button" role="radio" aria-checked={art === wahl} className={art === wahl ? "haupt klein" : ""}
            onClick={() => setArt(wahl)}>{wahl === "passwort" ? "E-Mail und Passwort" : "Name und PIN"}</button>
        ))}
      </div>
      {art === "passwort" ? <>
        <label>E-Mail-Adresse<input value={benutzer} type="email" autoComplete="off" required onChange={(e) => setBenutzer(e.target.value)} /></label>
        <label>Passwort<input value={passwort} type="password" autoComplete="new-password" required onChange={(e) => setPasswort(e.target.value)} /></label>
      </> : <>
        <label>Dein Name, wie er auf der Login-Seite steht<input value={benutzer} autoComplete="off" required placeholder="Vorname Nachname"
          onChange={(e) => setBenutzer(e.target.value)} /></label>
        <label>PIN<input value={passwort} type="password" inputMode="numeric" autoComplete="off" required onChange={(e) => setPasswort(e.target.value)} /></label>
      </>}
      <span className="leise">Ich tippe {art === "passwort" ? "dein Passwort" : "deine PIN"} einmal bei {name} ein und vergesse es danach. Gespeichert wird nur die Anmeldung, wie bei „angemeldet bleiben“.</span>
      <button className="haupt klein" type="submit" disabled={Boolean(beschaeftigt)}>{beschaeftigt === "anmelden" ? "Starte …" : "Anmelden"}</button>
    </form>
  );

  if (!portal.verbunden || neu) {
    return (
      <>
        {anmelden}
        {meldung && <span className={meldung.startsWith("Abgemeldet") ? "leise" : "fehler"} role="alert">{meldung}</span>}
        {fehlbild && <>
          <span className="leise">So sah die Seite danach aus:</span>
          <img className="portalbild" src={fehlbild} alt={`Die Login-Seite von ${name} nach dem Versuch`} />
        </>}
      </>
    );
  }
  return (
    <>
      <dl className="werte">
        <dt>Angemeldet als</dt><dd>{portal.email}</dd>
        <dt>Zuletzt gelesen</dt><dd>{portal.zuletzt_abgerufen_am ? vorKurzem(portal.zuletzt_abgerufen_am) : "noch nicht"}</dd>
        <dt>Kennt</dt><dd>{portal.seiten ? `${portal.seiten} Seiten` : "noch keine Seiten"}</dd>
      </dl>
      {portal.status === "fehler" && <span className="fehler" role="alert">{portal.fehler}</span>}
      {portal.erkundung && (
        <span className={portal.erkundung.zustand === "fehler" ? "fehler" : "leise"}>
          {portal.erkundung.zustand === "laeuft" && <><span className="punkt an" /> Ich lerne {name} kennen: </>}
          {portal.erkundung.schritt}
        </span>
      )}
      {erkundungsfehler && fehlbild && <img className="portalbild" src={fehlbild} alt={`So sah ${name} beim Kennenlernen aus`} />}
      {portal.erkundung?.gefunden && portal.erkundung.gefunden.length > 0 && (
        <details className="leise">
          <summary>Welche Seiten ich gefunden habe</summary>
          {portal.erkundung.gefunden.join(" · ")}
        </details>
      )}
      <form className="entwurfsfrage" onSubmit={(e) => {
        e.preventDefault();
        void tue("fragen", async () => {
          await frage(`/portale/${id}/fragen`, { methode: "POST", daten: { frage: probe }, schluessel });
          setProbe("");
          return "Ich schaue nach. Die Antwort steht gleich unter Heute.";
        });
      }}>
        <input value={probe} maxLength={600} aria-label={`Frage an ${name}`} placeholder={id === "crm" ? "Wie viele Verträge wurden gestern gemacht?" : "Welche Ausgaben hatte ich im Januar?"}
          onChange={(e) => setProbe(e.target.value)} />
        <button className="haupt klein" type="submit" disabled={Boolean(beschaeftigt) || !probe.trim()}>Fragen</button>
      </form>
      <details className="spalte eng" open={!portal.seiten || portal.seiten < 3 || undefined}>
        <summary className="leise">Wo soll ich anfangen?{portal.startseite ? " · eigene Startseite" : ""}</summary>
        <span className="leise">Öffne die Seite, die ich lesen soll, in {name} (etwa eine Deal-Ansicht), kopier die Adresse oben aus dem Browser
          und füg sie hier ein. Diese Seite lese ich dann immer mit.</span>
        <form className="entwurfsfrage" onSubmit={(e) => {
          e.preventDefault();
          void tue("start", async () => {
            await frage(`/portale/${id}/startseite`, { methode: "PUT", daten: { adresse: start ?? "" }, schluessel });
            setStart(null);
            return start ? "Gemerkt. Ich lerne " + name + " jetzt von dort aus kennen." : "Ich fange wieder auf der üblichen Startseite an.";
          });
        }}>
          <input value={start ?? portal.startseite ?? ""} inputMode="url" aria-label="Startseite" placeholder="https://…"
            onChange={(e) => setStart(e.target.value)} />
          <button className="klein" type="submit" disabled={Boolean(beschaeftigt) || lernt || start === null}>Hier anfangen</button>
        </form>
      </details>
      <div className="knopfreihe drei">
        <button type="button" className={sicher ? "gefahr" : ""} disabled={Boolean(beschaeftigt)}
          onClick={() => (sicher ? void tue("ab", async () => {
            await frage(`/portale/${id}`, { methode: "DELETE", schluessel });
            setSicher(false);
            return "Abgemeldet. Die Anmeldung und alles, was ich über das Portal gelernt hatte, sind gelöscht.";
          }) : setSicher(true))}>{sicher ? "Wirklich abmelden?" : "Abmelden"}</button>
        <button type="button" disabled={Boolean(beschaeftigt)} onClick={() => setNeu(true)}>Neu anmelden</button>
        <button type="button" disabled={Boolean(beschaeftigt) || lernt} onClick={() => void tue("erkunden", async () => {
          await frage(`/portale/${id}/erkunden`, { methode: "POST", schluessel });
          return "";
        })}>{lernt ? "Lerne gerade …" : "Neu kennenlernen"}</button>
      </div>
      {meldung && <span className="leise" role="status">{meldung}</span>}
    </>
  );
}
