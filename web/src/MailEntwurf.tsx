import { useState } from "react";

import { EntwurfDateien, erwaehntAnhang } from "./EntwurfDateien";
import type { Datei, MailAnhang } from "./EntwurfDateien";
import { frage } from "./server";

export type Entwurf = {
  id: string; status: "wird_geschrieben" | "offen" | "fehler"; anlass: string; an: string[]; an_name: string; betreff: string; text: string;
  offene_punkte: string[]; fehler: string; antwort: boolean; im_blick: boolean; nachfassen: boolean; schritt: string | null; sendebereit: boolean; hindernis: string;
  dateien?: Datei[]; anhaenge_der_mail?: MailAnhang[];
  postfach_id?: string | null; postfach?: string; postfach_privat?: boolean; postfach_waehlbar?: boolean; mit_signatur?: boolean; senden_am?: string | null;
};
type Postfach = { id: string; name: string; privat: boolean };

const SCHRITTE: Record<string, string> = {
  lesen: "Ich lese die Mail und ihre Anhänge …", schreiben: "Ich schreibe den Entwurf …", ausfuellen: "Ich fülle das Formular aus …",
};
type Eigenschaften = { schluessel: string; entwurf: Entwurf; geaendert: () => void; postfaecher?: Postfach[] };

/** Der Satz, aus welchem Postfach ein Entwurf hinausgeht. Mit nur einem Postfach steht nichts da. */
export function ausPostfach(entwurf: Pick<Entwurf, "postfach" | "postfach_privat" | "antwort">, anzahl: number): string {
  if (anzahl < 2 || !entwurf.postfach) return "";
  return `Geht aus dem Postfach „${entwurf.postfach}“${entwurf.postfach_privat ? " (privat)" : ""}${entwurf.antwort ? ", weil die Mail dort ankam" : ""}.`;
}

/** Wann eine geplante Mail hinausgeht, in Worten: „Mo., 7. Dez., 08:00 Uhr“. */
export function geplantText(zeit: string): string {
  const wann = new Date(zeit);
  return `${wann.toLocaleDateString("de-DE", { weekday: "short", day: "numeric", month: "short" })}, ${wann.toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" })} Uhr`;
}

/** Der Vorschlag für „Später senden“: der nächste Morgen um acht, in der Form des Eingabefelds (Ortszeit). */
export function spaeterVorschlag(jetzt = new Date()): string {
  const morgen = new Date(jetzt.getFullYear(), jetzt.getMonth(), jetzt.getDate() + (jetzt.getHours() < 7 ? 0 : 1), 8, 0);
  const zwei = (zahl: number) => String(zahl).padStart(2, "0");
  return `${morgen.getFullYear()}-${zwei(morgen.getMonth() + 1)}-${zwei(morgen.getDate())}T08:00`;
}

/** Adressen aus einem Eingabefeld: getrennt durch Komma, Semikolon oder Leerzeichen. */
export function adressen(eingabe: string): string[] {
  return eingabe.split(/[\s,;]+/).map((teil) => teil.trim()).filter(Boolean);
}

/** Ein Mail-Entwurf unter „Braucht dein Ja“: lesen, ändern, senden oder verwerfen. Erst „Senden“ lässt ihn hinaus. */
export function MailEntwurf({ schluessel, entwurf, geaendert, postfaecher = [] }: Eigenschaften) {
  const [bearbeitet, setBearbeitet] = useState(false);
  const [text, setText] = useState(entwurf.text);
  const [an, setAn] = useState(entwurf.an.join(", "));
  const [betreff, setBetreff] = useState(entwurf.betreff);
  const [beschaeftigt, setBeschaeftigt] = useState(false);
  const [meldung, setMeldung] = useState("");
  const [sicher, setSicher] = useState(false);
  const [imBlick, setImBlick] = useState(entwurf.im_blick);
  const [spaeter, setSpaeter] = useState("");                 // leer: sofort senden; sonst der gewählte Zeitpunkt
  const basis = `/post/entwuerfe/${entwurf.id}`;
  const empfaenger = entwurf.an_name || entwurf.an.join(", ") || "noch ohne Empfänger";
  const art = entwurf.nachfassen ? "NACHFASSEN BEI" : entwurf.antwort ? "ANTWORT AN" : "NEUE MAIL AN";

  async function tue(pfad: string, daten?: unknown) {
    setBeschaeftigt(true);
    setMeldung("");
    try {
      await frage(pfad, { methode: "POST", daten, schluessel });
      geaendert();
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
    setBeschaeftigt(false);
  }

  if (entwurf.status === "wird_geschrieben") {
    return (
      <div className="karte mailentwurf">
        <span className="tippkopf"><span className="gold">{art} {empfaenger.toUpperCase()}</span></span>
        <span className="leise"><span className="punkt an" /> {SCHRITTE[entwurf.schritt ?? ""] ?? SCHRITTE.schreiben}</span>
      </div>
    );
  }

  const aenderungen = bearbeitet ? { text, an: adressen(an), betreff, im_blick: imBlick } : { im_blick: imBlick };
  const ohneAdresse = !entwurf.antwort && adressen(bearbeitet ? an : entwurf.an.join(",")).length === 0;
  return (
    <div className={`karte mailentwurf ${entwurf.status === "fehler" ? "fehlerhaft" : ""}`}>
      <span className="tippkopf">
        <span className="gold">{art} {empfaenger.toUpperCase()}</span>
        <span>GEHT NACH AUSSEN</span>
      </span>
      {bearbeitet ? (
        <>
          <label>An<input value={an} inputMode="email" placeholder="name@firma.de" onChange={(e) => setAn(e.target.value)} /></label>
          {!entwurf.antwort && <label>Betreff<input value={betreff} onChange={(e) => setBetreff(e.target.value)} /></label>}
          <textarea value={text} rows={9} maxLength={8000} aria-label="Text der Mail" onChange={(e) => setText(e.target.value)} />
        </>
      ) : (
        <button className="mailtext" type="button" onClick={() => setBearbeitet(true)} aria-label="Entwurf ändern">
          {entwurf.betreff && <strong>{entwurf.betreff}</strong>}
          <span>{entwurf.text}</span>
          <span className="leise">An: {entwurf.an.join(", ") || "– bitte eintragen –"} · Tippen zum Ändern</span>
        </button>
      )}
      <EntwurfDateien schluessel={schluessel} entwurfId={entwurf.id} dateien={entwurf.dateien ?? []}
        anhaengeDerMail={entwurf.anhaenge_der_mail ?? []} geaendert={geaendert} />
      {erwaehntAnhang(bearbeitet ? text : entwurf.text) && (entwurf.dateien ?? []).length === 0 && (
        <span className="fehler">Im Text steht „anbei“, aber es hängt keine Datei an.</span>
      )}
      {postfaecher.length > 1 && entwurf.postfach_waehlbar ? (
        <label>Senden aus
          <select value={entwurf.postfach_id ?? ""} disabled={beschaeftigt} onChange={(e) => {
            setBeschaeftigt(true);
            void frage(basis, { methode: "PATCH", daten: { postfach_id: e.target.value }, schluessel })
              .then(geaendert, (grund: Error) => setMeldung(grund.message)).finally(() => setBeschaeftigt(false));
          }}>
            {postfaecher.map((f) => <option key={f.id} value={f.id}>{f.name}{f.privat ? " (privat)" : ""}</option>)}
          </select>
        </label>
      ) : ausPostfach(entwurf, postfaecher.length) && <span className="leise">{ausPostfach(entwurf, postfaecher.length)}</span>}
      {entwurf.mit_signatur && <span className="leise">Deine Signatur hänge ich beim Senden an.</span>}
      {entwurf.offene_punkte.length > 0 && (
        <span className="leise">Offen: {entwurf.offene_punkte.join(" · ")}</span>
      )}
      {entwurf.nachfassen ? <span className="leise">Gehört zu einem Vorgang unter „Im Blick“. Danach warte ich wieder auf Antwort.</span> : (
        <label className="haken">
          <input type="checkbox" checked={imBlick} onChange={(e) => setImBlick(e.target.checked)} />
          Im Blick behalten und nachfassen, falls keine Antwort kommt
        </label>
      )}
      {entwurf.status === "fehler" && <span className="fehler">{entwurf.fehler}</span>}
      {!bearbeitet && entwurf.hindernis && <span className="fehler">{entwurf.hindernis}.{entwurf.hindernis.includes("Text") ? " Tippe den Text an, um ihn zu ändern." : ""}</span>}
      {meldung && <span className="fehler" role="alert">{meldung}</span>}
      {entwurf.senden_am ? (
        <>
          <span className="geplant">Geplant: Geht am {geplantText(entwurf.senden_am)} von selbst hinaus.</span>
          <div className="knopfreihe zwei">
            <button type="button" className={sicher ? "gefahr" : ""} disabled={beschaeftigt}
              onClick={() => (sicher ? void tue(`${basis}/verwerfen`) : setSicher(true))}>{sicher ? "Wirklich verwerfen?" : "Verwerfen"}</button>
            <button type="button" disabled={beschaeftigt} onClick={() => void tue(`${basis}/planung-aufheben`)}>Doch nicht senden</button>
          </div>
        </>
      ) : (
        <>
          {spaeter && (
            <label>Senden am
              <input type="datetime-local" value={spaeter} onChange={(e) => setSpaeter(e.target.value)} />
            </label>
          )}
          <div className="knopfreihe zwei">
            <button type="button" className={sicher ? "gefahr" : ""} disabled={beschaeftigt}
              onClick={() => (sicher ? void tue(`${basis}/verwerfen`) : setSicher(true))}>{sicher ? "Wirklich verwerfen?" : "Verwerfen"}</button>
            <button className="haupt klein" type="button" disabled={beschaeftigt || (!bearbeitet && !entwurf.sendebereit) || ohneAdresse || (bearbeitet && !text.trim())}
              onClick={() => void (spaeter ? tue(`${basis}/planen`, { ...aenderungen, senden_am: new Date(spaeter).toISOString() }) : tue(`${basis}/senden`, aenderungen))}>
              {beschaeftigt ? "Sende …" : spaeter ? "Zu dieser Zeit senden" : entwurf.status === "fehler" ? "Noch einmal senden" : "Senden"}</button>
          </div>
          {entwurf.status !== "fehler" && (
            <button className="schlicht" type="button" disabled={beschaeftigt} onClick={() => setSpaeter(spaeter ? "" : spaeterVorschlag())}>
              {spaeter ? "Lieber gleich senden" : "Später senden …"}</button>
          )}
        </>
      )}
    </div>
  );
}
