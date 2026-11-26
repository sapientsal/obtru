import { useEffect, useState } from "react";

import { frage } from "./server";
import { vorWann } from "./texte";

type Termin = { titel: string; beginn: string; ende: string; ganztag: boolean; ort: string; online: boolean };
type Mail = { id: string; von?: string; an?: string; betreff: string; worum: string; am: string };
type Stand = { verbunden: boolean; heute?: string; termine?: Termin[]; mails_warten_auf_antwort?: Mail[]; du_wartest_auf_antwort?: Mail[] };

/** Die Uhrzeit eines Termins, zum Beispiel „10:00–11:00“. */
export function terminZeit(termin: { beginn: string; ende: string; ganztag: boolean }): string {
  return termin.ganztag ? "ganztägig" : `${termin.beginn.slice(11, 16)}–${termin.ende.slice(11, 16)}`;
}

/** Auf der Seite Heute: die Termine des Tages und offene Antworten aus dem verbundenen Postfach. */
export function Post({ schluessel }: { schluessel: string }) {
  const [stand, setStand] = useState<Stand | null>(null);
  useEffect(() => {
    frage<Stand>("/post", { schluessel }).then(setStand, () => undefined);
  }, [schluessel]);

  if (!stand?.verbunden || !stand.heute) return null;
  const heute = (stand.termine ?? []).filter((t) => t.beginn.slice(0, 10) <= stand.heute! && t.ende.slice(0, 10) >= stand.heute!);
  const warten = stand.mails_warten_auf_antwort ?? [];
  const offen = stand.du_wartest_auf_antwort ?? [];
  const mail = (m: Mail, wer: string) => (
    <span className="zeile hoch" key={m.id}>
      <span><strong>{wer}</strong><span className="leise">{m.worum || m.betreff}</span></span>
      <span className="leise knapp">{vorWann(`${m.am}T12:00:00`)}</span>
    </span>
  );

  return (
    <>
      <section className="spalte eng">
        <h2 className="etikett">TERMINE HEUTE · {heute.length}</h2>
        {heute.length > 0 ? (
          <div className="karte liste">
            {heute.map((t) => (
              <span className="zeile hoch" key={t.titel + t.beginn}>
                <span><strong>{t.titel}</strong>{(t.ort || t.online) && <span className="leise">{t.ort || "online"}</span>}</span>
                <span className="leise knapp">{terminZeit(t)}</span>
              </span>
            ))}
          </div>
        ) : <p className="leer">Heute steht kein Termin im Kalender.</p>}
      </section>
      {warten.length > 0 && (
        <section className="spalte eng">
          <h2 className="etikett">MAILS, DIE AUF DICH WARTEN · {warten.length}</h2>
          <div className="karte liste">{warten.slice(0, 5).map((m) => mail(m, m.von ?? ""))}</div>
        </section>
      )}
      {offen.length > 0 && (
        <section className="spalte eng">
          <h2 className="etikett">DU WARTEST AUF ANTWORT · {offen.length}</h2>
          <div className="karte liste">{offen.slice(0, 5).map((m) => mail(m, `an ${m.an ?? ""}`))}</div>
        </section>
      )}
    </>
  );
}
