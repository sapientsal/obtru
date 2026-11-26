import { useEffect, useRef, useState } from "react";

import { frage, holeAnsicht, sendeRoh } from "./server";
import { Unterschrift } from "./Unterschrift";

export type Datei = {
  id: string; name: string; typ: string; herkunft: "ausgefuellt" | "hochgeladen" | "aus_der_mail"; groesse: number; seiten: number;
  unterschrift_noetig: boolean; unterschrieben: boolean; hat_unterschriftsfeld: boolean; hinweis: string; vorschau: boolean;
  felder: { id: string; bezeichnung: string; wert: string }[];
};
export type MailAnhang = { id: string; name: string; groesse: number };
type Stelle = { seite: number; x: number; y: number };

const HOECHSTENS = 3 * 1024 * 1024;
const HERKUNFT = { ausgefuellt: "Von Obtru ausgefüllt", hochgeladen: "Von dir angehängt", aus_der_mail: "Aus der Mail" };

/** Die Größe einer Datei zum Lesen: „820 KB“, „1,4 MB“. */
export function groesse(bytes: number): string {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1).replace(".", ",")} MB`;
}

/** Ob der Text von einem Anhang spricht. Dann sollte auch einer dabei sein. */
export function erwaehntAnhang(text: string): boolean {
  return /\b(anbei|im anhang|angehängt|beigefügt)\b/i.test(text);
}

type Eigenschaften = { schluessel: string; entwurfId: string; dateien: Datei[]; anhaengeDerMail: MailAnhang[]; geaendert: () => void };

/** Die Dateien, die mit dem Entwurf hinausgehen: ansehen, Felder prüfen, unterschreiben, eigene anhängen. */
export function EntwurfDateien({ schluessel, entwurfId, dateien, anhaengeDerMail, geaendert }: Eigenschaften) {
  const [meldung, setMeldung] = useState("");
  const [beschaeftigt, setBeschaeftigt] = useState(false);
  const auswahl = useRef<HTMLInputElement>(null);
  const basis = `/post/entwuerfe/${entwurfId}/dateien`;
  const zusammen = dateien.reduce((summe, d) => summe + d.groesse, 0);
  const nochNicht = anhaengeDerMail.filter((a) => !dateien.some((d) => d.name === a.name));

  async function tue(arbeit: () => Promise<unknown>) {
    setBeschaeftigt(true);
    setMeldung("");
    try {
      await arbeit();
      geaendert();
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
    setBeschaeftigt(false);
  }

  function lade(datei: File | undefined) {
    if (!datei) return;
    if (datei.size > HOECHSTENS) return setMeldung("Die Datei ist größer als 3 MB. So groß geht sie mit einer Mail nicht hinaus.");
    void tue(() => sendeRoh(`${basis}?name=${encodeURIComponent(datei.name)}`, datei, datei.type, schluessel));
  }

  return (
    <div className="dateien">
      {dateien.map((datei) => <DateiKarte key={datei.id} datei={datei} basis={basis} schluessel={schluessel} geaendert={geaendert} />)}
      {dateien.length > 0 && <span className="leise">Zusammen {groesse(zusammen)} von höchstens 3 MB.</span>}
      {nochNicht.map((anhang) => (
        <button key={anhang.id} className="schlicht links" type="button" disabled={beschaeftigt}
          onClick={() => void tue(() => frage(`${basis}/aus_der_mail`, { methode: "POST", daten: { anhang: anhang.id }, schluessel }))}>
          „{anhang.name}“ AUS DER MAIL BEIFÜGEN
        </button>
      ))}
      <button className="schlicht links" type="button" disabled={beschaeftigt} onClick={() => auswahl.current?.click()}>
        {beschaeftigt ? "LADE …" : "DATEI ANHÄNGEN"}
      </button>
      <input ref={auswahl} type="file" hidden accept=".pdf,.png,.jpg,.jpeg,.gif,.webp,.txt,.csv,.doc,.docx,.xls,.xlsx"
        onChange={(e) => { lade(e.target.files?.[0]); e.target.value = ""; }} />
      {meldung && <span className="fehler" role="alert">{meldung}</span>}
    </div>
  );
}

type Karte = { datei: Datei; basis: string; schluessel: string; geaendert: () => void };

function DateiKarte({ datei, basis, schluessel, geaendert }: Karte) {
  const [ansicht, setAnsicht] = useState(datei.unterschrift_noetig && !datei.unterschrieben);
  const [seite, setSeite] = useState(0);
  const [bild, setBild] = useState("");
  const [felderOffen, setFelderOffen] = useState(false);
  const [werte, setWerte] = useState<Record<string, string>>({});
  const [zeichnen, setZeichnen] = useState(false);
  const [stelleWaehlen, setStelleWaehlen] = useState(false);
  const [stelle, setStelle] = useState<Stelle | null>(null);
  const [beschaeftigt, setBeschaeftigt] = useState(false);
  const [meldung, setMeldung] = useState("");
  const [version, setVersion] = useState(0);
  const pfad = `${basis}/${datei.id}`;
  const stand = `${datei.unterschrieben}|${datei.felder.map((f) => f.wert).join("|")}`;
  const istPdf = datei.typ === "application/pdf";

  useEffect(() => {
    if (!ansicht || !datei.vorschau) return;
    let adresse = "";
    let aktiv = true;
    holeAnsicht(`${pfad}/vorschau?seite=${seite}`, schluessel).then((url) => {
      adresse = url;
      if (aktiv) setBild(url); else URL.revokeObjectURL(url);
    }, () => setMeldung("Die Vorschau ließ sich nicht laden"));
    return () => { aktiv = false; if (adresse) URL.revokeObjectURL(adresse); };
  }, [ansicht, seite, pfad, schluessel, stand, version, datei.vorschau]);

  async function tue(arbeit: () => Promise<unknown>) {
    setBeschaeftigt(true);
    setMeldung("");
    try {
      await arbeit();
      setVersion((v) => v + 1);
      geaendert();
      return true;
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
      return false;
    } finally {
      setBeschaeftigt(false);
    }
  }

  function getippt(ereignis: React.MouseEvent<HTMLImageElement>) {
    if (!stelleWaehlen) return;
    const kante = ereignis.currentTarget.getBoundingClientRect();
    setStelle({ seite, x: (ereignis.clientX - kante.left) / kante.width, y: (ereignis.clientY - kante.top) / kante.height });
    setStelleWaehlen(false);
    setZeichnen(true);
  }

  function unterschreiben(blob: Blob) {
    const ort = stelle ? `?seite=${stelle.seite}&x=${stelle.x.toFixed(4)}&y=${stelle.y.toFixed(4)}` : "";
    void tue(() => sendeRoh(`${pfad}/unterschrift${ort}`, blob, "image/png", schluessel, "POST")).then((ok) => {
      if (ok) { setZeichnen(false); setStelle(null); setAnsicht(true); setSeite(stelle?.seite ?? seite); }
    });
  }

  const zustand = datei.unterschrieben ? <span className="marke gut">Unterschrieben</span>
    : datei.unterschrift_noetig ? <span className="marke schlecht">Braucht deine Unterschrift</span> : null;
  return (
    <div className="datei">
      <span className="zeilenkopf">
        <span><strong>{datei.name}</strong><span className="leise">{HERKUNFT[datei.herkunft]} · {groesse(datei.groesse)}</span></span>
        {zustand}
      </span>
      {datei.hinweis && !datei.unterschrieben && <span className="leise">{datei.hinweis}</span>}
      {ansicht && datei.vorschau && (
        <div className={`vorschau ${stelleWaehlen ? "waehlen" : ""}`}>
          {bild ? <img src={bild} alt={`Vorschau von ${datei.name}, Seite ${seite + 1}`} onClick={getippt} /> : <span className="leise">Lade die Vorschau …</span>}
          {stelle && stelle.seite === seite && <span className="stelle" style={{ left: `${stelle.x * 100}%`, top: `${stelle.y * 100}%` }} />}
          {datei.seiten > 1 && (
            <span className="seiten">
              <button type="button" className="schlicht" disabled={seite === 0} onClick={() => setSeite(seite - 1)}>‹</button>
              <span className="leise">Seite {seite + 1} von {datei.seiten}</span>
              <button type="button" className="schlicht" disabled={seite >= datei.seiten - 1} onClick={() => setSeite(seite + 1)}>›</button>
            </span>
          )}
        </div>
      )}
      {stelleWaehlen && <span className="gold">Tipp in der Vorschau auf die Stelle, an der du unterschreiben willst.</span>}
      {felderOffen && (
        <form className="felder" onSubmit={(e) => {
          e.preventDefault();
          void tue(() => frage(pfad, { methode: "PATCH", daten: { werte: { ...Object.fromEntries(datei.felder.map((f) => [f.id, f.wert])), ...werte } }, schluessel }))
            .then((ok) => ok && (setFelderOffen(false), setWerte({}), setAnsicht(true)));
        }}>
          {datei.felder.map((feld) => (
            <label key={feld.id}>{feld.bezeichnung}
              <input value={werte[feld.id] ?? feld.wert} maxLength={200} onChange={(e) => setWerte({ ...werte, [feld.id]: e.target.value })} />
            </label>
          ))}
          {datei.unterschrieben && <span className="leise">Nach einer Änderung unterschreibst du noch einmal.</span>}
          <div className="knopfreihe zwei">
            <button type="button" onClick={() => { setFelderOffen(false); setWerte({}); }}>Abbrechen</button>
            <button className="haupt klein" type="submit" disabled={beschaeftigt}>Übernehmen</button>
          </div>
        </form>
      )}
      {zeichnen && <Unterschrift beschaeftigt={beschaeftigt} fertig={unterschreiben} abbrechen={() => { setZeichnen(false); setStelle(null); }} />}
      {meldung && <span className="fehler" role="alert">{meldung}</span>}
      {!zeichnen && !felderOffen && (
        <span className="knopfzeile">
          {datei.vorschau && <button className="schlicht links" type="button" onClick={() => setAnsicht(!ansicht)}>{ansicht ? "ZUKLAPPEN" : "ANSEHEN"}</button>}
          {datei.felder.length > 0 && <button className="schlicht links" type="button" onClick={() => setFelderOffen(true)}>FELDER PRÜFEN</button>}
          {istPdf && (datei.hat_unterschriftsfeld
            ? <button className="schlicht links" type="button" onClick={() => { setStelle(null); setZeichnen(true); }}>{datei.unterschrieben ? "NEU UNTERSCHREIBEN" : "UNTERSCHREIBEN"}</button>
            : <button className="schlicht links" type="button" onClick={() => { setAnsicht(true); setStelleWaehlen(true); }}>{datei.unterschrieben ? "NEU UNTERSCHREIBEN" : "UNTERSCHREIBEN"}</button>)}
          {istPdf && datei.hat_unterschriftsfeld && !stelleWaehlen && (
            <button className="schlicht links" type="button" onClick={() => { setAnsicht(true); setStelleWaehlen(true); }}>ANDERE STELLE</button>
          )}
          {datei.unterschrift_noetig && !datei.unterschrieben && (
            <button className="schlicht links leise" type="button" disabled={beschaeftigt}
              onClick={() => void tue(() => frage(pfad, { methode: "PATCH", daten: { unterschrift_noetig: false }, schluessel }))}>BRAUCHT KEINE</button>
          )}
          <button className="schlicht links leise" type="button" disabled={beschaeftigt}
            onClick={() => void tue(() => frage(pfad, { methode: "DELETE", schluessel }))}>ENTFERNEN</button>
        </span>
      )}
    </div>
  );
}
