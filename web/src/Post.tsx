import { useState } from "react";

import type { Entwurf } from "./MailEntwurf";
import type { Vorgang } from "./Vorgaenge";
import { vorWann } from "./texte";

type Termin = { titel: string; beginn: string; ende: string; ganztag: boolean; ort: string; online: boolean; postfach?: string };
export type PostfachKurz = { id: string; name: string; email: string; privat: boolean; haupt: boolean; status: string };
type Mail = {
  id: string; von?: string; an?: string; betreff: string; worum: string; am: string; im_blick?: boolean; um?: string; art?: string; antwort_offen?: boolean;
  anhaenge?: { name: string; typ: string; groesse: number }[]; postfach?: string;
};
export type PostStand = {
  verbunden: boolean; heute?: string; termine?: Termin[]; mails_warten_auf_antwort?: Mail[]; du_wartest_auf_antwort?: Mail[]; neu_im_postfach?: Mail[];
  entwuerfe?: (Entwurf & { bezug_id: string | null })[];
  vorgaenge?: Vorgang[]; postfaecher?: PostfachKurz[];
};

/** Die Uhrzeit eines Termins, zum Beispiel „10:00–11:00“. */
export function terminZeit(termin: { beginn: string; ende: string; ganztag: boolean }): string {
  return termin.ganztag ? "ganztägig" : `${termin.beginn.slice(11, 16)}–${termin.ende.slice(11, 16)}`;
}

/** Neue Mails ohne die, die schon unter „warten auf dich“ stehen, und ohne Automatisches. */
export function neuOhneWartende<M extends { id: string; art?: string }>(neu: M[], warten: { id: string }[]): M[] {
  const schon = new Set(warten.map((m) => m.id));
  return neu.filter((m) => !schon.has(m.id) && m.art !== "automatisch");
}

/** Auf der Seite Heute: die Termine des Tages und offene Antworten aus dem verbundenen Postfach. */
type Eigenschaften = {
  stand: PostStand | null;
  /** Stößt einen Entwurf an. Gibt eine Meldung zurück, wenn es nicht geklappt hat, sonst nichts. */
  entwirf: (mailId: string, art: "antwort" | "nachfassen", anlass: string) => Promise<string | void>;
  imBlick: (mailId: string) => Promise<void>;
};

export function Post({ stand, entwirf, imBlick }: Eigenschaften) {
  const [offen, setOffen] = useState<string | null>(null);
  const [anlass, setAnlass] = useState("");
  const [beschaeftigt, setBeschaeftigt] = useState(false);
  const [fehler, setFehler] = useState("");

  if (!stand?.verbunden || !stand.heute) return null;
  const heute = (stand.termine ?? []).filter((t) => t.beginn.slice(0, 10) <= stand.heute! && t.ende.slice(0, 10) >= stand.heute!);
  const inArbeit = new Set((stand.entwuerfe ?? []).map((e) => e.bezug_id).filter(Boolean));
  const warten = stand.mails_warten_auf_antwort ?? [];
  const offenAn = stand.du_wartest_auf_antwort ?? [];
  const neu = neuOhneWartende(stand.neu_im_postfach ?? [], warten);
  const mail = (m: Mail, wer: string, art: "antwort" | "nachfassen") => (
    <div className="zeile hoch spalte-zeile" key={m.id}>
      <span className="zeilenkopf">
        <span><strong>{wer}</strong><span className="leise">{m.worum || m.betreff}</span>
          {m.postfach && <span className="leise">Postfach {m.postfach}</span>}</span>
        <span className="leise knapp">{m.um ? `${vorWann(`${m.am}T12:00:00`)} ${m.um}` : vorWann(`${m.am}T12:00:00`)}</span>
      </span>
      {(m.anhaenge ?? []).length > 0 && (
        <span className="anhaenge" aria-label="Anhänge">
          {m.anhaenge!.map((a) => <span className="anhang" key={a.name}>{a.name}</span>)}
        </span>
      )}
      {offen === m.id ? (
        <form className="entwurfsfrage" onSubmit={(e) => {
          e.preventDefault();
          setBeschaeftigt(true);
          setFehler("");
          void entwirf(m.id, art, anlass).then((meldung) => {
            setBeschaeftigt(false);
            if (meldung) return setFehler(meldung);              // das Feld bleibt offen, damit man sieht, warum nichts entstand
            setOffen(null);
            setAnlass("");
          });
        }}>
          <input autoFocus value={anlass} maxLength={600} aria-label="Was soll in der Mail stehen?"
            placeholder={art === "antwort" ? "Was soll ich antworten? (kann leer bleiben)" : "Worauf soll ich hinweisen? (kann leer bleiben)"}
            onChange={(e) => setAnlass(e.target.value)} />
          <div className="knopfreihe zwei">
            <button type="button" onClick={() => setOffen(null)}>Abbrechen</button>
            <button className="haupt klein" type="submit" disabled={beschaeftigt}>{beschaeftigt ? "Einen Moment …" : "Entwerfen"}</button>
          </div>
          {fehler && <span className="fehler" role="alert">{fehler}</span>}
        </form>
      ) : inArbeit.has(m.id) ? <span className="leise">Entwurf liegt oben bei „Braucht dein Ja“.</span> : (
        <span className="knopfzeile">
          <button className="schlicht links" type="button" onClick={() => { setOffen(m.id); setAnlass(""); setFehler(""); }}>
            {art === "antwort" ? "ANTWORT ENTWERFEN" : "JETZT NACHFASSEN"}
          </button>
          {art === "nachfassen" && (m.im_blick
            ? <span className="leise">Im Blick</span>
            : <button className="schlicht links" type="button" disabled={beschaeftigt}
              onClick={() => { setBeschaeftigt(true); void imBlick(m.id).finally(() => setBeschaeftigt(false)); }}>IM BLICK BEHALTEN</button>)}
        </span>
      )}
    </div>
  );

  return (
    <>
      <section className="spalte eng">
        <h2 className="etikett">TERMINE HEUTE · {heute.length}</h2>
        {heute.length > 0 ? (
          <div className="karte liste">
            {heute.map((t) => (
              <span className="zeile hoch" key={t.titel + t.beginn}>
                <span><strong>{t.titel}</strong>{(t.ort || t.online) && <span className="leise">{t.ort || "online"}</span>}
                  {t.postfach && <span className="leise">Postfach {t.postfach}</span>}</span>
                <span className="leise knapp">{terminZeit(t)}</span>
              </span>
            ))}
          </div>
        ) : <p className="leer">Heute steht kein Termin im Kalender.</p>}
      </section>
      {warten.length > 0 && (
        <section className="spalte eng">
          <h2 className="etikett">MAILS, DIE AUF DICH WARTEN · {warten.length}</h2>
          <div className="karte liste">{warten.slice(0, 5).map((m) => mail(m, m.von ?? "", "antwort"))}</div>
        </section>
      )}
      {neu.length > 0 && (
        <section className="spalte eng">
          <h2 className="etikett">NEU IM POSTFACH · {neu.length}</h2>
          <div className="karte liste">{neu.slice(0, 6).map((m) => mail(m, m.von ?? "", "antwort"))}</div>
          <span className="leise">Die letzten 24 Stunden, ohne die Mails, die oben schon auf dich warten.</span>
        </section>
      )}
      {offenAn.length > 0 && (
        <section className="spalte eng">
          <h2 className="etikett">DU WARTEST AUF ANTWORT · {offenAn.length}</h2>
          <div className="karte liste">{offenAn.slice(0, 5).map((m) => mail(m, `an ${m.an ?? ""}`, "nachfassen"))}</div>
        </section>
      )}
    </>
  );
}
