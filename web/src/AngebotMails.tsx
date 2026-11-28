import { useCallback, useEffect, useState } from "react";

import { frage } from "./server";

export type AngebotMail = {
  id: string; haendler_name: string; ansprechpartner: string; an: string; betreff: string; text: string; stueck: number; status: string; fehler: string; anhaenge: string[];
};
export type MailZahl = { entwuerfe: number; wird_gesendet: number; fehler: number; gesendet: number };
type Stand = { mails: AngebotMail[]; zahl: MailZahl; schreibt: { zustand: string; schritt: string } | null };

/** Was auf dem großen Knopf steht: wie viele Mails mit einem Ja rausgehen. */
export function freigabeText(anzahl: number, sicher: boolean): string {
  const mails = anzahl === 1 ? "1 Mail" : `${anzahl} Mails`;
  return sicher ? `Wirklich ${mails} an Händler senden?` : `Alle ${anzahl} freigeben und senden`;
}

/** Der Knopf an einer einzelnen Mail: erst „Nur diese senden“, beim zweiten Tipp die Rückfrage. */
export function einzelSendenText(haendler: string, sicher: boolean): string {
  return sicher ? `Wirklich an ${haendler} senden?` : "Nur diese Mail senden";
}

/** Die Mails an Händler: als Stapel prüfen, einzeln ändern oder verwerfen, dann mit einem Ja senden. */
export function AngebotMails({ schluessel }: { schluessel: string }) {
  const [stand, setStand] = useState<Stand | null>(null);
  const [offen, setOffen] = useState<string | null>(null);
  const [bearbeitet, setBearbeitet] = useState<{ betreff: string; text: string } | null>(null);
  const [sicher, setSicher] = useState(false);
  const [einzelnSicher, setEinzelnSicher] = useState<string | null>(null);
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
  const stueck = bereit.reduce((summe, m) => summe + m.stueck, 0);
  const schreiben = (neu: boolean) => void tue(async () => {
    await frage(`/angebote/mails/schreiben${neu ? "?neu=true" : ""}`, { methode: "POST", schluessel });
    return "";
  });

  return (
    <section className="karte spalte angebotmails">
      <div className="mailskopf">
        <div>
          <h2>Mails an Händler</h2>
          <span className="leise">{bereit.length === 0 ? "Gerade wartet keine Mail auf dein Ja." :
            `${bereit.length} bereit · zusammen ${stueck.toLocaleString("de-DE")} Fahrzeuge`}{stand.zahl.gesendet > 0 ? ` · ${stand.zahl.gesendet} gesendet` : ""}</span>
        </div>
      </div>
      {stand.schreibt?.zustand === "laeuft" && <span className="leise"><span className="punkt an" /> {stand.schreibt.schritt}</span>}
      {stand.schreibt?.zustand === "fehler" && <span className="fehler">{stand.schreibt.schritt}</span>}
      {stand.zahl.wird_gesendet > 0 && <span className="leise"><span className="punkt an" /> Sende gerade, noch {stand.zahl.wird_gesendet} …</span>}
      {bereit.length > 0 && (
        <div className="spalte eng">
          <button className={sicher ? "gefahr breit" : "haupt breit"} type="button" disabled={arbeitet} onClick={() => {
            if (!sicher) return setSicher(true);
            setSicher(false);
            void tue(async () => {
              const antwort = await frage<{ freigegeben: number }>("/angebote/mails/freigeben",
                { methode: "POST", daten: { mails: bereit.map((m) => m.id) }, schluessel });
              return `${antwort.freigegeben} freigegeben. Ich sende sie jetzt nacheinander aus deinem Gmail, mit Kopie an HubSpot.`;
            });
          }}>{freigabeText(bereit.length, sicher)}</button>
          {sicher && <button className="schlicht" type="button" onClick={() => setSicher(false)}>Doch nicht</button>}
        </div>
      )}
      {meldung && <span className="leise" role="status">{meldung}</span>}
      <div className="mailliste">
        {bereit.map((m) => {
          const auf = offen === m.id;
          return (
            <div className={`mailzeile${auf ? " auf" : ""}${m.status === "fehler" ? " fehlerhaft" : ""}`} key={m.id}>
              <button className="mailzeilenkopf" type="button" aria-expanded={auf}
                onClick={() => { setOffen(auf ? null : m.id); setBearbeitet(null); setEinzelnSicher(null); }}>
                <span className="mailwer">
                  <strong>{m.haendler_name}</strong>
                  <span className="leise">{m.ansprechpartner ? `${m.ansprechpartner} · ` : ""}{m.an}</span>
                </span>
                <span className="stueck">{m.stueck} Stück</span>
              </button>
              {m.status === "fehler" && <span className="fehler">Nicht gesendet: {m.fehler}</span>}
              {auf && (bearbeitet ? (
                <form className="spalte eng" onSubmit={(e) => {
                  e.preventDefault();
                  void tue(async () => {
                    await frage(`/angebote/mails/${m.id}`, { methode: "PUT", daten: bearbeitet, schluessel });
                    setBearbeitet(null);
                    return "Gespeichert. Diesen Entwurf schreibe ich nicht mehr von selbst neu.";
                  });
                }}>
                  <label>Betreff<input value={bearbeitet.betreff} onChange={(e) => setBearbeitet({ ...bearbeitet, betreff: e.target.value })} /></label>
                  <label>Text<textarea rows={14} value={bearbeitet.text} onChange={(e) => setBearbeitet({ ...bearbeitet, text: e.target.value })} /></label>
                  <div className="knopfreihe zwei">
                    <button type="button" onClick={() => setBearbeitet(null)}>Abbrechen</button>
                    <button className="haupt klein" type="submit">Speichern</button>
                  </div>
                </form>
              ) : (
                <div className="mailansicht">
                  <dl>
                    <dt>An</dt><dd>{m.ansprechpartner ? `${m.ansprechpartner} <${m.an}>` : m.an}</dd>
                    <dt>Betreff</dt><dd><strong>{m.betreff}</strong></dd>
                  </dl>
                  <div className="mailkoerper">{m.text}</div>
                  <div className="anhaenge">{m.anhaenge.map((name) => <span className="anhang" key={name}>{name}</span>)}</div>
                  <div className="knopfreihe zwei">
                    <button type="button" onClick={() => void tue(async () => {
                      await frage(`/angebote/mails/${m.id}/verwerfen`, { methode: "POST", schluessel });
                      setOffen(null);
                      return `Die Mail an ${m.haendler_name} geht nicht raus.`;
                    })}>Verwerfen</button>
                    <button type="button" onClick={() => setBearbeitet({ betreff: m.betreff, text: m.text })}>Ändern</button>
                  </div>
                  <button className={einzelnSicher === m.id ? "gefahr breit" : "haupt breit"} type="button" disabled={arbeitet} onClick={() => {
                    if (einzelnSicher !== m.id) return setEinzelnSicher(m.id);
                    setEinzelnSicher(null);
                    void tue(async () => {
                      await frage("/angebote/mails/freigeben", { methode: "POST", daten: { mails: [m.id] }, schluessel });
                      setOffen(null);
                      return `Die Mail an ${m.haendler_name} geht jetzt raus.`;
                    });
                  }}>{einzelSendenText(m.haendler_name, einzelnSicher === m.id)}</button>
                  {einzelnSicher === m.id && <button className="schlicht" type="button" onClick={() => setEinzelnSicher(null)}>Doch nicht</button>}
                </div>
              ))}
            </div>
          );
        })}
      </div>
      <div className="knopfzeile">
        <button className="schlicht links" type="button" disabled={arbeitet} onClick={() => schreiben(false)}>Für neue Listen schreiben</button>
        {bereit.length > 0 && <button className="schlicht links" type="button" disabled={arbeitet} onClick={() => schreiben(true)}>Alle neu schreiben</button>}
      </div>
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
