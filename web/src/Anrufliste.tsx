import { useState } from "react";

import { Kontakt, PersonZeile } from "./LeadFunde";
import { type Eintrag, ENDE, herkunft, type Stand, tagText, telVerweis, type Tue } from "./leadtexte";

const REIHENFOLGE = ["nicht_erreicht", "besetzt", "mailbox", "sekretariat", "rueckruf", "termin", "kein_interesse", "falsche_nummer", "nicht_mehr_anrufen"];

/** „Wie lief's?“: ein Tipp auf das Ergebnis, dazu eine kurze Notiz und, wenn man will, der Tag für den nächsten Anruf. */
function Ergebnis({ eintrag: e, stand, tue, zu }: { eintrag: Eintrag; stand: Stand; tue: Tue; zu: () => void }) {
  const [notiz, setNotiz] = useState("");
  const [wann, setWann] = useState("");
  const melde = (ergebnis: string) => void tue(`/leads/funde/${e.id}/anruf`, { ergebnis, notiz, wiedervorlage: wann || null }).then(zu);
  return (
    <div className="spalte eng">
      <strong>Wie lief's?</strong>
      <textarea rows={2} value={notiz} maxLength={1000} placeholder="Kurze Notiz: mit wem gesprochen, was vereinbart" aria-label="Notiz zum Anruf"
        onChange={(ev) => setNotiz(ev.target.value)} />
      <label className="leise">Wieder anrufen am (sonst setzt Obtru den Tag) <input type="date" value={wann} onChange={(ev) => setWann(ev.target.value)} /></label>
      <div className="knopfreihe drei">
        {REIHENFOLGE.map((kurz) => <button type="button" key={kurz} onClick={() => melde(kurz)}>{stand.ergebnisse[kurz] ?? kurz}</button>)}
      </div>
      <button className="schlicht" type="button" onClick={zu}>Abbrechen</button>
    </div>
  );
}

/** Ein Eintrag der Anrufliste: wen man anruft, womit man beginnt, und was beim letzten Mal war. */
function Zeile({ eintrag: e, stand, tue, sprechen }: { eintrag: Eintrag; stand: Stand; tue: Tue; sprechen: () => void }) {
  const [offen, setOffen] = useState(false);
  const person = e.kontakte.find((p) => p.name === e.wen);
  return (
    <div className="karte">
      <div className="kartenkopf"><strong className="termintitel">{e.name}</strong>
        <span className="chip grau">{e.versuche ? `Versuch ${e.versuche + 1}` : "Neu"}</span></div>
      <span className="leise">{[e.ort, e.website].filter(Boolean).join(" · ")}</span>
      <span>{e.warum_jetzt}</span>
      {e.frist && <span className="chip gold">Frist: {tagText(e.frist)}</span>}
      {person ? <PersonZeile person={person} stand={stand} tue={tue} /> : e.zentrale && <span className="leise">Zentrale: {e.zentrale}</span>}
      {e.gespraechseinstieg && <span className="einstieg">„{e.gespraechseinstieg}“</span>}
      {e.letzter && <span className="leise">Zuletzt am {tagText(e.letzter.erstellt_am)}: {stand.ergebnisse[e.letzter.ergebnis]}{e.letzter.notiz && ` · ${e.letzter.notiz}`}</span>}
      {e.versuche === 0 && herkunft(e) && <span className="leise">{herkunft(e)}</span>}
      {e.kontakt_alt && <span className="leise">Die Kontaktdaten sind älter als 90 Tage. <button className="schlicht" type="button" onClick={() => void tue(`/leads/funde/${e.id}/kontakt`)}>Neu prüfen</button></span>}
      {!e.nummer && <Kontakt fund={e} stand={stand} tue={tue} />}
      {offen ? <Ergebnis eintrag={e} stand={stand} tue={tue} zu={() => setOffen(false)} /> : (<>
        {e.nummer && stand.telefonanlage.verbunden && (
          <button className="haupt" type="button" onClick={() => void tue(`/leads/funde/${e.id}/anrufen`, {}).then((gut) => gut && setOffen(true))}>
            Über {stand.telefonanlage.name} anrufen · {e.nummer}</button>
        )}
        {e.nummer && <a className={`knopf ${stand.telefonanlage.verbunden ? "" : "haupt"}`} href={telVerweis(e.nummer)} onClick={() => setOffen(true)}>
          {stand.telefonanlage.verbunden ? "Mit diesem Gerät anrufen" : `Anrufen · ${e.nummer}`}</a>}
        {person?.handy && <a className="knopf" href={telVerweis(person.handy)} onClick={() => setOffen(true)}>Handy anrufen · {person.handy}</a>}
        <div className="knopfreihe zwei">
          <button type="button" onClick={() => setOffen(true)}>Ergebnis eintragen</button>
          <button type="button" onClick={sprechen}>Per Sprache erzählen</button>
        </div>
        <button className="schlicht" type="button" onClick={() => void tue(`/leads/funde/${e.id}/liste`, { an: false })}>Von der Liste nehmen</button>
      </>)}
    </div>
  );
}

/** Die Anrufliste: wer heute dran ist, wer später, was erledigt ist, und die Sperrliste der Firma. */
export function Anrufliste({ stand, tue, sprechen, zuFunden }: { stand: Stand; tue: Tue; sprechen: () => void; zuFunden: () => void }) {
  const { heute, spaeter, erledigt } = stand.anrufliste;
  return (
    <section className="spalte eng">
      {heute.length === 0 && (
        <p className="leer">{spaeter.length ? "Für heute ist niemand mehr dran." : "Noch niemand auf der Anrufliste."}{" "}
          <button className="schlicht" type="button" onClick={zuFunden}>Zu den Funden</button></p>
      )}
      {heute.map((e) => <Zeile key={e.id} eintrag={e} stand={stand} tue={tue} sprechen={sprechen} />)}
      {spaeter.length > 0 && (
        <details className="frueher"><summary>Später ({spaeter.length})</summary>
          {spaeter.map((e) => (
            <div className="frueherzeile gilt" key={e.id}><span><strong>{e.name}</strong> · wieder am {tagText(e.wiedervorlage)}</span>
              {e.letzter && <span className="leise">{stand.ergebnisse[e.letzter.ergebnis]}{e.letzter.notiz && ` · ${e.letzter.notiz}`}</span>}
              <button className="schlicht links" type="button" onClick={() => void tue(`/leads/funde/${e.id}/anruf`, { ergebnis: "rueckruf", notiz: "Vorgezogen", wiedervorlage: new Date().toISOString().slice(0, 10) })}>Heute schon anrufen</button>
            </div>
          ))}
        </details>
      )}
      {erledigt.length > 0 && (
        <details className="frueher"><summary>Erledigt ({erledigt.length})</summary>
          {erledigt.map((e) => (
            <div className="frueherzeile gilt" key={e.id}><span><strong>{e.name}</strong> · {ENDE[e.anruf_stand] ?? e.anruf_stand}</span>
              {e.letzter?.notiz && <span className="leise">{e.letzter.notiz}</span>}</div>
          ))}
        </details>
      )}
      {stand.gesperrt.length > 0 && (
        <details className="frueher"><summary>Sperrliste eurer Firma ({stand.gesperrt.length})</summary>
          <span className="leise">Wer hier steht, wollte nicht mehr angerufen werden. Obtru schlägt ihn niemandem in eurer Firma mehr vor.</span>
          {stand.gesperrt.map((s) => (
            <div className="frueherzeile gilt" key={s.id}><span><strong>{s.name}</strong> · seit {tagText(s.erstellt_am)}</span><span className="leise">{s.grund}</span>
              <button className="schlicht links" type="button" onClick={() => void tue(`/leads/sperren/${s.id}`, undefined, "DELETE")}>Sperre aufheben (nur Inhaber und Führungskräfte)</button></div>
          ))}
        </details>
      )}
    </section>
  );
}
