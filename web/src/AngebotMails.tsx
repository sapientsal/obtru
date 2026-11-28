import { useCallback, useEffect, useState } from "react";

import { frage } from "./server";

export type AngebotMail = {
  id: string; haendler_name: string; an: string; betreff: string; text: string; stueck: number; status: string; fehler: string; anhaenge: string[];
};
export type MailZahl = { entwuerfe: number; wird_gesendet: number; fehler: number; gesendet: number };
type Stand = { mails: AngebotMail[]; zahl: MailZahl; schreibt: { zustand: string; schritt: string } | null };

/** Was auf dem großen Knopf steht: wie viele Mails mit einem Ja rausgehen. */
export function freigabeText(anzahl: number, sicher: boolean): string {
  const mails = anzahl === 1 ? "1 Mail" : `${anzahl} Mails`;
  return sicher ? `Wirklich ${mails} an Händler senden?` : `Alle ${anzahl} freigeben und senden`;
}

/** Die Mails an Händler: als Stapel prüfen, einzeln ändern oder verwerfen, dann mit einem Ja senden. */
export function AngebotMails({ schluessel }: { schluessel: string }) {
  const [stand, setStand] = useState<Stand | null>(null);
  const [offen, setOffen] = useState<string | null>(null);
  const [bearbeitet, setBearbeitet] = useState<{ betreff: string; text: string } | null>(null);
  const [sicher, setSicher] = useState(false);
  const [meldung, setMeldung] = useState("");

  const lade = useCallback(() => { frage<Stand>("/angebote/mails", { schluessel }).then(setStand, () => undefined); }, [schluessel]);
  useEffect(lade, [lade]);
  const arbeitet = stand?.schreibt?.zustand === "laeuft" || (stand?.zahl.wird_gesendet ?? 0) > 0;
  useEffect(() => {
    if (!arbeitet) return undefined;
    const uhr = window.setInterval(lade, 2500);
    return () => window.clearInterval(uhr);
  }, [arbeitet, lade]);

  async function tue(arbeit: () => Promise<string>) {
    setMeldung("");
    try {
      setMeldung(await arbeit());
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
    lade();
  }

  if (!stand) return null;
  const bereit = stand.mails.filter((m) => m.status === "entwurf" || m.status === "fehler");
  return (
    <section className="karte spalte">
      <h2 className="etikett">MAILS AN HÄNDLER · {bereit.length} WARTEN AUF DEIN JA</h2>
      <span className="leise">Für jede neue Liste schreibe ich jedem passenden Händler eine Mail, mit den Listen im Anhang. Raus geht
        erst etwas, wenn du freigibst: aus deinem Gmail, mit Kopie an HubSpot.</span>
      {stand.schreibt && <span className={stand.schreibt.zustand === "fehler" ? "fehler" : "leise"}>
        {stand.schreibt.zustand === "laeuft" && <span className="punkt an" />} {stand.schreibt.schritt}</span>}
      {stand.zahl.wird_gesendet > 0 && <span className="leise"><span className="punkt an" /> Sende gerade, noch {stand.zahl.wird_gesendet} …</span>}
      {stand.zahl.gesendet > 0 && <span className="leise">Bisher gesendet: {stand.zahl.gesendet}</span>}
      {bereit.map((m) => (
        <article className="spalte eng" key={m.id}>
          <button className="zeilenkopf schlicht links" type="button" onClick={() => { setOffen(offen === m.id ? null : m.id); setBearbeitet(null); }}>
            <span><strong>{m.haendler_name}</strong> <span className="leise">· {m.stueck} Stück · {m.an}</span></span>
          </button>
          {m.status === "fehler" && <span className="fehler">Nicht gesendet: {m.fehler}</span>}
          {offen === m.id && (bearbeitet ? (
            <form className="spalte eng" onSubmit={(e) => {
              e.preventDefault();
              void tue(async () => {
                await frage(`/angebote/mails/${m.id}`, { methode: "PUT", daten: bearbeitet, schluessel });
                setBearbeitet(null);
                return "Gespeichert.";
              });
            }}>
              <input value={bearbeitet.betreff} aria-label="Betreff" onChange={(e) => setBearbeitet({ ...bearbeitet, betreff: e.target.value })} />
              <textarea rows={12} value={bearbeitet.text} aria-label="Text" onChange={(e) => setBearbeitet({ ...bearbeitet, text: e.target.value })} />
              <div className="knopfreihe zwei">
                <button type="button" onClick={() => setBearbeitet(null)}>Abbrechen</button>
                <button className="haupt klein" type="submit">Speichern</button>
              </div>
            </form>
          ) : (
            <>
              <strong>{m.betreff}</strong>
              <span className="vorschau" style={{ whiteSpace: "pre-wrap" }}>{m.text}</span>
              <span className="leise">Anhang: {m.anhaenge.join(", ") || "keiner"}</span>
              <span className="knopfzeile">
                <button className="schlicht links" type="button" onClick={() => setBearbeitet({ betreff: m.betreff, text: m.text })}>ÄNDERN</button>
                <button className="schlicht links leise" type="button" onClick={() => void tue(async () => {
                  await frage(`/angebote/mails/${m.id}/verwerfen`, { methode: "POST", schluessel });
                  return `Die Mail an ${m.haendler_name} geht nicht raus.`;
                })}>VERWERFEN</button>
              </span>
            </>
          ))}
        </article>
      ))}
      {bereit.length > 0 && (
        <button className={sicher ? "gefahr breit" : "haupt breit"} type="button" disabled={arbeitet} onClick={() => {
          if (!sicher) return setSicher(true);
          setSicher(false);
          void tue(async () => {
            const antwort = await frage<{ freigegeben: number }>("/angebote/mails/freigeben", { methode: "POST", daten: { mails: bereit.map((m) => m.id) }, schluessel });
            return `${antwort.freigegeben} freigegeben. Ich sende sie jetzt nacheinander.`;
          });
        }}>{freigabeText(bereit.length, sicher)}</button>
      )}
      {sicher && <button className="schlicht" type="button" onClick={() => setSicher(false)}>DOCH NICHT</button>}
      <button className="schlicht links" type="button" disabled={arbeitet} onClick={() => void tue(async () => {
        await frage("/angebote/mails/schreiben", { methode: "POST", schluessel });
        return "";
      })}>ENTWÜRFE FÜR NEUE LISTEN SCHREIBEN</button>
      {meldung && <span className="leise" role="status">{meldung}</span>}
    </section>
  );
}

/** Unter Heute: Liegen Mails an Händler bereit, steht hier ein Hinweis, der zu den Angebotslisten führt. */
export function AngebotHinweis({ schluessel, oeffnen }: { schluessel: string; oeffnen: () => void }) {
  const [zahl, setZahl] = useState<MailZahl | null>(null);
  useEffect(() => { frage<MailZahl>("/angebote/mails/zahl", { schluessel }).then(setZahl, () => undefined); }, [schluessel]);
  if (!zahl || zahl.entwuerfe + zahl.fehler === 0) return null;
  return (
    <section className="spalte eng">
      <h2 className="etikett">HÄNDLER-ANGEBOTE</h2>
      <button className="karte tipp warm" type="button" onClick={oeffnen}>
        <span className="tippkopf"><span className="gold">MAILS AN HÄNDLER</span><span>{zahl.entwuerfe} BEREIT</span></span>
        <span>{zahl.entwuerfe === 1 ? "1 Mail mit passenden Fahrzeugen wartet" : `${zahl.entwuerfe} Mails mit passenden Fahrzeugen warten`} auf dein Ja
          {zahl.fehler ? `, ${zahl.fehler} ließen sich nicht senden` : ""}.</span>
      </button>
    </section>
  );
}
