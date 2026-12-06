import { useState } from "react";

import { frage } from "./server";
import { vorKurzem } from "./texte";

export type Fach = {
  id: string; adapter: "outlook" | "gmail"; fach: string; bezeichnung: string; privat: boolean; email: string; name: string; status: string; fehler: string;
  zuletzt_abgerufen_am: string | null; postfach: boolean;
};
type Eigenschaften = { schluessel: string; dienst: "outlook" | "gmail"; faecher: Fach[]; hoechstens: number; geaendert: () => void };

/** Wie ein Postfach in der Liste heißt: der eigene Name, sonst die Adresse; dahinter, ob es privat ist. */
export function fachTitel(fach: Pick<Fach, "bezeichnung" | "email" | "privat">): string {
  return `${fach.bezeichnung || fach.email}${fach.privat ? " · privat" : ""}`;
}

/** Mehrere Postfächer je Dienst: jedem einen Namen geben, es als privat kennzeichnen, weitere verbinden, einzeln trennen. */
export function WeiterePostfaecher({ schluessel, dienst, faecher, hoechstens, geaendert }: Eigenschaften) {
  const [meldung, setMeldung] = useState("");
  const [gut, setGut] = useState(true);
  const [beschaeftigt, setBeschaeftigt] = useState(false);
  const [offen, setOffen] = useState(false);
  const [sicher, setSicher] = useState<string | null>(null);
  const [neu, setNeu] = useState({ email: "", passwort: "", bezeichnung: "" });
  const eigene = faecher.filter((f) => f.adapter === dienst);
  const name = dienst === "outlook" ? "Outlook" : "Gmail";
  if (eigene.length === 0) return null;                    // das erste Postfach verbindet der Block darüber

  async function tue(ablauf: () => Promise<string | void>) {
    setMeldung("");
    setBeschaeftigt(true);
    try {
      setMeldung((await ablauf()) ?? "");
      setGut(true);
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
      setGut(false);
    }
    setBeschaeftigt(false);
    geaendert();
  }
  const aendere = (fach: Fach, daten: object, text: string) => tue(async () => {
    await frage(`/anbindungen/postfaecher/${fach.id}`, { methode: "PATCH", daten, schluessel });
    return text;
  });
  const verbindeOutlook = () => tue(async () => {
    const antwort = await frage<{ adresse: string }>("/anbindungen/outlook/verbinden?weiteres=true", { methode: "POST", schluessel });
    window.location.href = antwort.adresse;                // weiter zur Anmeldung bei Microsoft, dort das andere Konto wählen
  });

  return (
    <div className="spalte eng">
      {eigene.map((fach) => (
        <div className="spalte eng postfachzeile" key={fach.id}>
          <span><strong>{fachTitel(fach)}</strong>{fach.bezeichnung && <span className="leise"> {fach.email}</span>}</span>
          {fach.fach !== "" && (
            <span className="leise">{fach.status === "fehler" ? fach.fehler : `Zuletzt abgerufen: ${fach.zuletzt_abgerufen_am ? vorKurzem(fach.zuletzt_abgerufen_am) : "noch nicht"}`}</span>
          )}
          <label>Name dieses Postfachs
            <input defaultValue={fach.bezeichnung} maxLength={40} placeholder="etwa Geschäftlich, Vertrieb, Privat" disabled={beschaeftigt}
              onBlur={(e) => e.target.value.trim() !== fach.bezeichnung && void aendere(fach, { bezeichnung: e.target.value }, "Gespeichert.")} />
          </label>
          <label className="haken">
            <input type="checkbox" checked={fach.privat} disabled={beschaeftigt}
              onChange={(e) => void aendere(fach, { privat: e.target.checked }, e.target.checked
                ? "Als privat gekennzeichnet. Daraus schlage ich nichts für die Firma vor, und neue Mails schreibe ich nicht von hier, außer du wählst es."
                : "Nicht mehr als privat gekennzeichnet.")} />
            Das ist ein privates Postfach
          </label>
          {fach.fach !== "" && dienst === "gmail" && (
            <label className="haken">
              <input type="checkbox" checked={fach.postfach} disabled={beschaeftigt}
                onChange={(e) => void aendere(fach, { postfach: e.target.checked }, e.target.checked ? "Ich lese dieses Postfach." : "Ausgeschaltet. Was ich daraus gelesen hatte, ist gelöscht.")} />
              Obtru liest dieses Postfach
            </label>
          )}
          {fach.fach !== "" && (
            <button className="schlicht links" type="button" disabled={beschaeftigt} onClick={() => (sicher === fach.id ? void tue(async () => {
              await frage(`/anbindungen/postfaecher/${fach.id}`, { methode: "DELETE", schluessel });
              setSicher(null);
              return "Getrennt. Alles, was ich daraus gelesen hatte, ist gelöscht.";
            }) : setSicher(fach.id))}>{sicher === fach.id ? "WIRKLICH TRENNEN?" : "DIESES POSTFACH TRENNEN"}</button>
          )}
        </div>
      ))}
      {eigene.length >= hoechstens ? <span className="leise">Mehr als {hoechstens} {name}-Postfächer gehen nicht.</span>
        : dienst === "outlook" ? (
          <button type="button" disabled={beschaeftigt} onClick={() => void verbindeOutlook()}>Weiteres Outlook-Postfach verbinden</button>
        ) : !offen ? <button type="button" onClick={() => setOffen(true)}>Weiteres Gmail-Postfach verbinden</button> : (
          <form className="portalanmeldung" onSubmit={(e) => {
            e.preventDefault();
            void tue(async () => {
              await frage("/anbindungen/gmail", { methode: "POST", daten: { ...neu, weiteres: true }, schluessel });
              setOffen(false);
              return "Verbunden. Ich hole jetzt die Mails der letzten zwei Wochen.";
            }).finally(() => setNeu({ email: "", passwort: "", bezeichnung: "" }));
          }}>
            <label>Gmail-Adresse<input type="email" value={neu.email} required autoComplete="off" onChange={(e) => setNeu({ ...neu, email: e.target.value })} /></label>
            <label>App-Passwort (16 Zeichen)<input type="password" value={neu.passwort} required autoComplete="off" onChange={(e) => setNeu({ ...neu, passwort: e.target.value })} /></label>
            <label>Name dieses Postfachs<input value={neu.bezeichnung} maxLength={40} placeholder="etwa Privat" onChange={(e) => setNeu({ ...neu, bezeichnung: e.target.value })} /></label>
            <div className="knopfreihe zwei">
              <button type="button" onClick={() => setOffen(false)}>Abbrechen</button>
              <button className="haupt klein" type="submit" disabled={beschaeftigt}>{beschaeftigt ? "Prüfe die Anmeldung …" : "Verbinden"}</button>
            </div>
          </form>
        )}
      {meldung && <span className={gut ? "leise" : "fehler"} role="status">{meldung}</span>}
    </div>
  );
}
