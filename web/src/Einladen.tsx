import { type FormEvent, useState } from "react";

import { type Anmeldung, frage } from "./server";

/** Den Link, den die eingeladene Person öffnet. */
export function einladungsLink(schluessel: string, ursprung = window.location.origin): string {
  return `${ursprung}/?einladung=${encodeURIComponent(schluessel)}`;
}

/** Auf der Admin-Seite: eine Firma mit echtem Konto anlegen oder eine Testfirma samt Daten übergeben, und den Einladungslink holen. */
export function Einladen({ schluessel, geaendert, testfirmen = [] }: {
  schluessel: string; geaendert: () => void; testfirmen?: { id: string; name: string }[] }) {
  const [von, setVon] = useState("");
  const [firma, setFirma] = useState("");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [link, setLink] = useState("");
  const [meldung, setMeldung] = useState("");

  async function absenden(ereignis: FormEvent) {
    ereignis.preventDefault();
    setMeldung("");
    try {
      const antwort = await frage<{ schluessel: string; gueltig_tage: number }>(von ? `/admin/firmen/${von}/uebergeben` : "/admin/einladungen", {
        methode: "POST", daten: { firma, name, email }, schluessel,
      });
      setLink(einladungsLink(antwort.schluessel));
      setMeldung(`Der Link gilt ${antwort.gueltig_tage} Tage und nur einmal. Schick ihn der Person, sie legt damit ihr Passwort selbst fest.`);
      setFirma(""); setName(""); setEmail(""); setVon("");
      geaendert();
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
  }

  return (
    <section className="spalte">
      <h2 className="etikett">FIRMA EINLADEN · ECHTES KONTO MIT EIGENEM PASSWORT</h2>
      <form className="karte spalte" onSubmit={(e) => void absenden(e)}>
        {testfirmen.length > 0 && <label>Woher<select value={von} onChange={(e) => setVon(e.target.value)}>
          <option value="">Neue, leere Firma</option>
          {testfirmen.map((t) => <option key={t.id} value={t.id}>{t.name} übergeben, mit allen Daten</option>)}
        </select></label>}
        {von && <span className="leise">Das Inhaber-Konto dieser Testfirma geht mit Anbindungen, Listen und Gedächtnis an die Person.
          Die anderen Testkonten der Firma werden abgeschaltet. Danach darf das Konto Mails senden.</span>}
        <label>{von ? "Neuer Name der Firma" : "Firma"}<input value={firma} required onChange={(e) => setFirma(e.target.value)} /></label>
        <label>Name der Person<input value={name} required onChange={(e) => setName(e.target.value)} /></label>
        <label>E-Mail-Adresse<input type="email" value={email} required onChange={(e) => setEmail(e.target.value)} /></label>
        <button className="haupt klein" type="submit">Einladung erstellen</button>
        {link && (
          <>
            <input readOnly value={link} aria-label="Einladungslink" onFocus={(e) => e.target.select()} />
            <button type="button" onClick={() => void navigator.clipboard?.writeText(link)}>Link kopieren</button>
          </>
        )}
        {meldung && <span className={link ? "leise" : "fehler"} role="status">{meldung}</span>}
      </form>
    </section>
  );
}

/** Auf der Startseite, wenn jemand den Einladungslink öffnet: das eigene Passwort festlegen. */
export function PasswortFestlegen({ einladung, fertig }: { einladung: string; fertig: (ergebnis: Anmeldung) => void }) {
  const [passwort, setPasswort] = useState("");
  const [nochmal, setNochmal] = useState("");
  const [fehler, setFehler] = useState("");
  const [laeuft, setLaeuft] = useState(false);

  async function absenden(ereignis: FormEvent) {
    ereignis.preventDefault();
    if (passwort !== nochmal) return setFehler("Die beiden Passwörter sind nicht gleich");
    setFehler("");
    setLaeuft(true);
    try {
      const ergebnis = await frage<Anmeldung>("/einladung", { methode: "POST", daten: { schluessel: einladung, passwort } });
      window.history.replaceState(null, "", window.location.pathname);
      fertig(ergebnis);
    } catch (grund) {
      setFehler(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
    setLaeuft(false);
  }

  return (
    <form className="spalte" onSubmit={(e) => void absenden(e)}>
      <p className="leise breit">Willkommen bei Obtru. Leg dein Passwort fest, mindestens 10 Zeichen. Nur du kennst es.</p>
      <label>Neues Passwort<input type="password" autoComplete="new-password" minLength={10} required value={passwort}
        onChange={(e) => setPasswort(e.target.value)} /></label>
      <label>Noch einmal<input type="password" autoComplete="new-password" minLength={10} required value={nochmal}
        onChange={(e) => setNochmal(e.target.value)} /></label>
      {fehler && <p className="fehler" role="alert">{fehler}</p>}
      <button className="haupt" type="submit" disabled={laeuft}>Passwort festlegen und anmelden</button>
    </form>
  );
}
