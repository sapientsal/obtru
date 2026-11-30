import { useCallback, useEffect, useState } from "react";

import { frage } from "./server";
import { vorWann } from "./texte";

type Signal = { was: string; tage: number };
type Sucher = { quellenart: string; wozu: string; anfragen: string[] };
export type Auftrag = {
  id: string; frage: string; status: string; stufe: string | null; erstellt_am: string; hinweise: string[];
  auftrag: { ziel: string; sucht: string; land: string; regionen: string[]; signale: Signal[]; pflichtfelder: string[]; ausschluesse: string[] };
  plan: { sucher: Sucher[] };
};
type Profil = { angebot: string; zielkunden: string; gebiet: string; ausschluesse: string };
type Stand = {
  auftraege: Auftrag[]; profil: Profil; quellenarten: Record<string, { ampel: string; name: string }>; felder: Record<string, string>;
  stufen: Record<string, { name: string; kurz: string; kosten: string }>;
};

const STATUS: Record<string, string> = { entwurf: "Wartet auf dein Ja", bestaetigt: "Bestätigt", laeuft: "Sucht gerade", fertig: "Fertig",
  fehler: "Hat nicht geklappt", gestoppt: "Gestoppt" };
const PROFIL: [keyof Profil, string, string][] = [["angebot", "Was wir anbieten", "z. B. Glasfaser-Verträge im Haustürvertrieb"],
  ["zielkunden", "Wen wir suchen", "z. B. Netzbetreiber, die Vertriebspartner brauchen"], ["gebiet", "Wo", "z. B. Niedersachsen und Hessen"],
  ["ausschluesse", "Wen wir nicht wollen", "z. B. Firmen, mit denen wir schon arbeiten"]];

/** Wo gesucht wird, etwa „Niedersachsen, Hessen“ oder „ganz Deutschland“. */
export function gebietText(a: Pick<Auftrag["auftrag"], "regionen" | "land">): string {
  return a.regionen.length ? a.regionen.join(", ") : `ganz ${a.land}`;
}

/** Die Zeile unter dem Ziel, etwa „Bestätigt · Gründlich“. */
export function statusText(a: Pick<Auftrag, "status" | "stufe">, stufen: Stand["stufen"]): string {
  return [STATUS[a.status] ?? a.status, a.stufe ? stufen[a.stufe]?.name ?? a.stufe : ""].filter(Boolean).join(" · ");
}

/** Ein Suchplan als Karte: was gesucht wird, wo, und die Knöpfe für das Ja. */
export function Suchplan({ auftrag: a, stand, tue }: { auftrag: Auftrag; stand: Stand; tue: (pfad: string, daten?: unknown) => void }) {
  const wartet = a.status === "entwurf";
  return (
    <div className={`karte ${wartet ? "jakarte" : ""}`}>
      <span className={`bereichsname ${wartet ? "gold" : ""}`}>Suchplan · {statusText(a, stand.stufen)} · {vorWann(a.erstellt_am)}</span>
      <strong className="termintitel">{a.auftrag.ziel}</strong>
      <span className="leise">Gebiet: {gebietText(a.auftrag)}</span>
      {a.auftrag.signale.length > 0 && (
        <span className="leise">Achtet auf: {a.auftrag.signale.map((s) => `${s.was} (höchstens ${s.tage} Tage alt)`).join("; ")}</span>
      )}
      <span className="leise">Auf jeder Karte: {a.auftrag.pflichtfelder.map((f) => stand.felder[f] ?? f).join(", ")}</span>
      {a.auftrag.ausschluesse.length > 0 && <span className="leise">Nicht gewünscht: {a.auftrag.ausschluesse.join("; ")}</span>}
      <details className="frueher" open={wartet}>
        <summary>Wo Obtru sucht ({a.plan.sucher.length} Stellen)</summary>
        {a.plan.sucher.map((s) => {
          const art = stand.quellenarten[s.quellenart];
          return (
            <div className="frueherzeile gilt" key={s.quellenart}>
              <span><strong>{art?.name ?? s.quellenart}</strong> {art?.ampel === "gelb" && <span className="chip grau">nur einzeln</span>}</span>
              {s.wozu && <span className="leise">{s.wozu}</span>}
              {s.anfragen.map((anfrage) => <span className="leise" key={anfrage}>„{anfrage}“</span>)}
            </div>
          );
        })}
      </details>
      {a.hinweise.map((h) => <span className="leise" key={h}>Hinweis: {h}</span>)}
      {wartet && (<>
        <div className="knopfreihe zwei">
          {Object.entries(stand.stufen).map(([kurz, s]) => (
            <button className={kurz === "gruendlich" ? "haupt klein" : ""} type="button" key={kurz} title={s.kurz}
              onClick={() => tue(`/leads/auftraege/${a.id}/bestaetigen`, { stufe: kurz })}>{s.name} · {s.kosten}</button>
          ))}
        </div>
        <button className="schlicht" type="button" onClick={() => tue(`/leads/auftraege/${a.id}/verwerfen`)}>Verwerfen</button>
      </>)}
      {a.status === "bestaetigt" && <span className="leise">Bestätigt. Die Suche selbst kommt mit dem nächsten Schritt dazu.</span>}
    </div>
  );
}

/** Lädt die Lead-Recherche und gibt den Stand samt „tue“ zurück (eine Aktion, danach neu laden). */
function useLeads(schluessel: string) {
  const [stand, setStand] = useState<Stand | null>(null);
  const [meldung, setMeldung] = useState("");
  const lade = useCallback(() => frage<Stand>("/leads", { schluessel }).then(setStand, () => undefined), [schluessel]);
  useEffect(() => void lade(), [lade]);
  const tue = useCallback((pfad: string, daten?: unknown, methode = "POST") => {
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
  return stand && auftrag ? <Suchplan auftrag={auftrag} stand={stand} tue={(pfad, daten) => void tue(pfad, daten)} /> : null;
}

/** Leads: sagen, wonach Obtru suchen soll, den Suchplan ansehen und bestätigen. Dazu das Profil der Firma. */
export function Leads({ schluessel, zurueck }: { schluessel: string; zurueck: () => void }) {
  const { stand, meldung, tue } = useLeads(schluessel);
  const [text, setText] = useState("");
  const [wartet, setWartet] = useState(false);
  const [profil, setProfil] = useState<Profil | null>(null);

  async function plane() {
    setWartet(true);
    if (await tue("/leads/auftraege", { text })) setText("");
    setWartet(false);
  }

  return (
    <main className="seite">
      <div className="kopfzeile">
        <span className="etikett">LEADS</span>
        <button className="schlicht nurhandy" type="button" onClick={zurueck}>ZURÜCK</button>
      </div>
      <h1 className="links">Leads</h1>
      <p className="leise">Sag Obtru, wen oder was du suchst. Du bekommst zuerst einen Suchplan. Gesucht wird erst nach deinem Ja, vorerst nur in Deutschland.</p>
      <div className="karte">
        <textarea rows={3} value={text} maxLength={1000} aria-label="Wonach soll Obtru suchen?"
          placeholder="z. B. Welche Netzbetreiber suchen gerade Vertriebspartner für Glasfaser?" onChange={(e) => setText(e.target.value)} />
        <button className="haupt klein" type="button" disabled={wartet || text.trim().length < 5} onClick={() => void plane()}>
          {wartet ? "Obtru plant …" : "Suchplan erstellen"}</button>
        {meldung && <span className="leise" role="status">{meldung}</span>}
      </div>
      {stand?.auftraege.length === 0 && <p className="leer">Noch kein Suchplan. Du kannst es Obtru auch einfach im Gespräch sagen.</p>}
      {stand?.auftraege.map((a) => <Suchplan key={a.id} auftrag={a} stand={stand} tue={(pfad, daten) => void tue(pfad, daten)} />)}
      {stand && (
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
      )}
    </main>
  );
}
