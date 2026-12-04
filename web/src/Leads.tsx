import { useCallback, useEffect, useState } from "react";

import { Anrufliste } from "./Anrufliste";
import { FundKarte, Suchplan } from "./LeadFunde";
import { type Profil, type Stand, type Tue } from "./leadtexte";
import { frage } from "./server";

const PROFIL: [keyof Profil, string, string][] = [["angebot", "Was wir anbieten", "z. B. Glasfaser-Verträge im Haustürvertrieb"],
  ["zielkunden", "Wen wir suchen", "z. B. Netzbetreiber, die Vertriebspartner brauchen"], ["gebiet", "Wo", "z. B. Niedersachsen und Hessen"],
  ["ausschluesse", "Wen wir nicht wollen", "z. B. Firmen, mit denen wir schon arbeiten"]];
type Reiter = "anrufe" | "funde" | "suche";

/** Lädt die Lead-Recherche und gibt den Stand samt „tue“ zurück (eine Aktion, danach neu laden). */
function useLeads(schluessel: string) {
  const [stand, setStand] = useState<Stand | null>(null);
  const [meldung, setMeldung] = useState("");
  const lade = useCallback(() => frage<Stand>("/leads", { schluessel }).then(setStand, () => undefined), [schluessel]);
  useEffect(() => void lade(), [lade]);
  const sucht = stand ? stand.auftraege.some((a) => a.status === "laeuft") || stand.funde.some((f) => f.kontakt_stand === "laeuft") : false;
  useEffect(() => {
    if (!sucht) return undefined;
    const uhr = window.setInterval(() => void lade(), 5000);          // solange gesucht wird: Funde erscheinen, sobald sie da sind
    return () => window.clearInterval(uhr);
  }, [sucht, lade]);
  const tue: Tue = useCallback((pfad, daten, methode = "POST") => {
    setMeldung("");
    return frage<{ meldung?: string }>(pfad, { methode, schluessel, daten }).then((antwort) => { setMeldung(antwort?.meldung ?? ""); return true; },
      (grund: Error) => { setMeldung(grund.message); return false; }).finally(lade);
  }, [schluessel, lade]);
  return { stand, meldung, tue };
}

/** Ein einzelner Suchplan im Gespräch, direkt zum Bestätigen. */
export function SuchplanImGespraech({ schluessel, id }: { schluessel: string; id: string }) {
  const { stand, tue } = useLeads(schluessel);
  const auftrag = stand?.auftraege.find((a) => a.id === id);
  return stand && auftrag ? <Suchplan auftrag={auftrag} stand={stand} tue={tue} /> : null;
}

/** Leads: die Anrufliste, die Funde und die Suche (Suchplan, Profil der Firma). */
export function Leads({ schluessel, zurueck, sprechen }: { schluessel: string; zurueck: () => void; sprechen: () => void }) {
  const { stand, meldung, tue } = useLeads(schluessel);
  const [reiter, setReiter] = useState<Reiter | null>(null);
  const [text, setText] = useState("");
  const [wartet, setWartet] = useState(false);
  const [profil, setProfil] = useState<Profil | null>(null);
  const [anlage, setAnlage] = useState({ schluessel_id: "", geheimnis: "", agent_id: "" });

  async function plane() {
    setWartet(true);
    if (await tue("/leads/auftraege", { text })) setText("");
    setWartet(false);
  }

  const dran = stand?.anrufliste.heute.length ?? 0;
  const aufListe = stand ? dran + stand.anrufliste.spaeter.length : 0;
  const offen = stand?.funde.filter((f) => !f.auf_liste_seit) ?? [];
  const jetzt: Reiter = reiter ?? (aufListe > 0 ? "anrufe" : offen.length > 0 ? "funde" : "suche");       // zuerst zeigen, wo etwas zu tun ist
  const knopf = (ziel: Reiter, name: string, zahl = 0) => (
    <button type="button" role="tab" aria-selected={jetzt === ziel} onClick={() => setReiter(ziel)}>{name}{zahl > 0 && <span className="anzahl">{zahl}</span>}</button>
  );

  return (
    <main className="seite">
      <div className="kopfzeile">
        <span className="etikett">LEADS</span>
        <button className="schlicht nurhandy" type="button" onClick={zurueck}>ZURÜCK</button>
      </div>
      <h1 className="links">Leads</h1>
      <div className="reiterleiste drei" role="tablist">{knopf("anrufe", "Anrufliste", dran)}{knopf("funde", "Funde", offen.length)}{knopf("suche", "Suche")}</div>
      {meldung && <p className="leise" role="status">{meldung}</p>}
      {stand && jetzt === "anrufe" && <Anrufliste stand={stand} tue={tue} sprechen={sprechen} zuFunden={() => setReiter("funde")} />}
      {stand && jetzt === "funde" && (
        <section className="spalte eng">
          {offen.length === 0 && <p className="leer">Keine neuen Funde. Unter „Suche“ sagst du Obtru, wen er finden soll.</p>}
          {offen.map((f) => <FundKarte key={f.id} fund={f} stand={stand} tue={tue} />)}
        </section>
      )}
      {stand && jetzt === "suche" && (
        <section className="spalte eng">
          <p className="leise">Sag Obtru, wen oder was du suchst. Du bekommst zuerst einen Suchplan. Gesucht wird erst nach deinem Ja, vorerst nur in Deutschland.</p>
          <div className="karte">
            <textarea rows={3} value={text} maxLength={1000} aria-label="Wonach soll Obtru suchen?"
              placeholder="z. B. Welche Netzbetreiber suchen gerade Vertriebspartner für Glasfaser?" onChange={(e) => setText(e.target.value)} />
            <button className="haupt klein" type="button" disabled={wartet || text.trim().length < 5} onClick={() => void plane()}>
              {wartet ? "Obtru plant …" : "Suchplan erstellen"}</button>
          </div>
          {stand.auftraege.length === 0 && <p className="leer">Noch kein Suchplan. Du kannst es Obtru auch einfach im Gespräch sagen.</p>}
          {stand.auftraege.map((a) => <Suchplan key={a.id} auftrag={a} stand={stand} tue={tue} />)}
          <details className="frueher" onToggle={() => setProfil(profil ?? stand.profil)}>
            <summary>Profil der Firma: was wir anbieten und wen wir suchen</summary>
            {profil && (<div className="karte">
              {PROFIL.map(([feld, titel, beispiel]) => (
                <label className="spalte eng" key={feld}><span className="leise">{titel}</span>
                  <textarea rows={2} value={profil[feld]} placeholder={beispiel} maxLength={feld === "gebiet" ? 300 : 600}
                    onChange={(e) => setProfil({ ...profil, [feld]: e.target.value })} /></label>
              ))}
              <button type="button" onClick={() => void tue("/leads/profil", profil, "PUT")}>Profil speichern</button>
              <span className="leise">Obtru ergänzt das Profil aus euren Gesprächen. Ändern können es Inhaber und Führungskräfte.</span>
            </div>)}
          </details>
          <details className="frueher">
            <summary>Telefonanlage: {stand.telefonanlage.verbunden ? `${stand.telefonanlage.name} verbunden (${stand.telefonanlage.agent})` : "CloudTalk verbinden"}</summary>
            <div className="karte">
              <span className="leise">Mit CloudTalk klingelt nach einem Tipp zuerst dein eigenes Telefon, dann wählt CloudTalk die Nummer. Obtru ruft nie von selbst an.
                Du brauchst aus CloudTalk einen API-Schlüssel (Access Key ID und Secret) und deine Agenten-ID.
                Sie werden verschlüsselt gespeichert. Die Schnittstelle gibt es bei CloudTalk erst ab dem Tarif „Essential“.</span>
              {stand.telefonanlage.verbunden
                ? <button type="button" onClick={() => void tue("/leads/telefonanlage", undefined, "DELETE")}>Verbindung trennen</button>
                : (<>
                  <input value={anlage.schluessel_id} placeholder="Access Key ID" aria-label="Access Key ID" autoComplete="off" onChange={(e) => setAnlage({ ...anlage, schluessel_id: e.target.value })} />
                  <input type="password" value={anlage.geheimnis} placeholder="Access Key Secret" aria-label="Access Key Secret" autoComplete="off" onChange={(e) => setAnlage({ ...anlage, geheimnis: e.target.value })} />
                  <input value={anlage.agent_id} placeholder="Deine Agenten-ID (eine Zahl)" aria-label="Agenten-ID" inputMode="numeric" onChange={(e) => setAnlage({ ...anlage, agent_id: e.target.value })} />
                  <button type="button" disabled={!anlage.schluessel_id || !anlage.geheimnis || !anlage.agent_id}
                    onClick={() => void tue("/leads/telefonanlage", anlage, "PUT").then((gut) => gut && setAnlage({ schluessel_id: "", geheimnis: "", agent_id: "" }))}>Verbinden</button>
                </>)}
            </div>
          </details>
          <p className="leise">Handynummern vom Datenanbieter: {stand.handynummern.an
            ? `eingeschaltet (${stand.handynummern.gefunden} von ${stand.handynummern.gefragt} Anfragen mit Treffer).`
            : "noch ausgeschaltet. Das kommt erst nach dem Test und der Rechtsprüfung."}</p>
        </section>
      )}
    </main>
  );
}
