import { useCallback, useEffect, useState } from "react";

import { frage } from "./server";
import { vorWann } from "./texte";

type Karte = { id: string; art: string; name: string; gehoert_zu: string; rolle: string; kurz: string; emails: string[]; vorschlaege: number };
type Fakt = { id: string; art: string; text: string; quelle: string; status: string; gilt_seit: string; galt_bis: string | null };
type Ansicht = { karte: Karte; fakten: Fakt[]; frueher: Fakt[]; aus_bereichen: Record<string, string[]> };

const ARTEN: [string, string][] = [["offen", "Offen"], ["vereinbart", "Vereinbart"], ["vorliebe", "Mag und mag nicht"], ["info", "Gut zu wissen"]];

/** Die Zeile unter dem Namen, etwa „Händler · Autohaus König“. */
export function unterzeile(k: Pick<Karte, "rolle" | "gehoert_zu" | "kurz">): string {
  return [k.rolle, k.gehoert_zu, k.kurz].filter(Boolean).join(" · ");
}

/** Karten für Menschen und Firmen: was Obtru über sie weiß, woher, und was noch auf dein Ja wartet. */
export function Kontakte({ schluessel }: { schluessel: string }) {
  const [suche, setSuche] = useState("");
  const [karten, setKarten] = useState<Karte[] | null>(null);
  const [offen, setOffen] = useState<Ansicht | null>(null);
  const [bearbeitet, setBearbeitet] = useState<{ id: string; text: string } | null>(null);

  const lade = useCallback((text: string) => {
    frage<{ karten: Karte[] }>(`/kontakte?suche=${encodeURIComponent(text)}`, { schluessel }).then((s) => setKarten(s.karten), () => undefined);
  }, [schluessel]);
  useEffect(() => {
    const warte = window.setTimeout(() => lade(suche), suche ? 250 : 0);
    return () => window.clearTimeout(warte);
  }, [suche, lade]);
  const zeige = useCallback(async (id: string) => setOffen(await frage<Ansicht>(`/kontakte/${id}`, { schluessel })), [schluessel]);

  async function tue(pfad: string, methode: string, daten?: unknown) {
    await frage(pfad, { methode, schluessel, daten }).catch(() => undefined);
    setBearbeitet(null);
    if (offen) await zeige(offen.karte.id);
    lade(suche);
  }

  if (offen) {
    const { karte, fakten, frueher, aus_bereichen: bereiche } = offen;
    const vorschlaege = fakten.filter((f) => f.status === "vorschlag");
    return (
      <section className="spalte eng kontakt">
        <button className="schlicht links" type="button" onClick={() => setOffen(null)}>‹ Alle Menschen und Firmen</button>
        <div className="karte"><strong className="termintitel">{karte.name}</strong><span className="leise">{unterzeile(karte)}</span>
          {karte.emails.length > 0 && <span className="leise">{karte.emails.join(", ")}</span>}</div>
        {vorschlaege.map((f) => (
          <div className="karte jakarte" key={f.id}>
            <span className="bereichsname gold">Vorschlag · {f.quelle}</span><span>{f.text}</span>
            <div className="knopfreihe zwei">
              <button type="button" onClick={() => void tue(`/kontakte/fakten/${f.id}`, "DELETE")}>Nicht übernehmen</button>
              <button className="haupt klein" type="button" onClick={() => void tue(`/kontakte/fakten/${f.id}/ja`, "POST")}>Übernehmen</button>
            </div>
          </div>
        ))}
        {ARTEN.map(([art, titel]) => {
          const passend = fakten.filter((f) => f.art === art && f.status === "gilt");
          if (!passend.length) return null;
          return (
            <div className="spalte eng" key={art}>
              <h2 className="gruppe">{titel}</h2>
              {passend.map((f) => bearbeitet?.id === f.id ? (
                <div className="karte" key={f.id}>
                  <textarea rows={2} value={bearbeitet.text} maxLength={400} onChange={(e) => setBearbeitet({ ...bearbeitet, text: e.target.value })} />
                  <div className="knopfreihe zwei"><button type="button" onClick={() => setBearbeitet(null)}>Abbrechen</button>
                    <button className="haupt klein" type="button" onClick={() => void tue(`/kontakte/fakten/${f.id}`, "PATCH", { text: bearbeitet.text })}>Speichern</button></div>
                </div>
              ) : (
                <div className="karte eintrag" key={f.id}>
                  <p>{f.text}</p>
                  <span className="leise">{f.quelle || "Ohne Quelle"} · gilt seit {vorWann(f.gilt_seit)}</span>
                  <span className="eintragknoepfe">
                    <button className="schlicht" type="button" onClick={() => setBearbeitet({ id: f.id, text: f.text })}>Ändern</button>
                    <button className="schlicht" type="button" onClick={() => void tue(`/kontakte/fakten/${f.id}/beenden`, "POST")}>{art === "offen" ? "Erledigt" : "Gilt nicht mehr"}</button>
                    <button className="schlicht" type="button" onClick={() => void tue(`/kontakte/fakten/${f.id}`, "DELETE")}>Vergessen</button>
                  </span>
                </div>
              ))}
            </div>
          );
        })}
        {Object.entries(bereiche).map(([bereich, saetze]) => (
          <div className="karte" key={bereich}><span className="bereichsname">Aus {bereich}</span>{saetze.map((s) => <span key={s}>{s}</span>)}</div>
        ))}
        {fakten.length === 0 && Object.keys(bereiche).length === 0 && <p className="leer">Noch nichts auf dieser Karte.</p>}
        {frueher.length > 0 && (
          <details className="frueher"><summary>Früher: was nicht mehr gilt</summary>
            {frueher.map((f) => <div className="frueherzeile" key={f.id}><span>{f.text}</span>
              <span className="leise">bis {f.galt_bis ? vorWann(f.galt_bis) : ""} · {f.quelle}</span></div>)}
          </details>
        )}
        <button className="schlicht" type="button" onClick={() => void tue(`/kontakte/${karte.id}`, "DELETE").then(() => setOffen(null))}>Diese Karte vergessen</button>
      </section>
    );
  }

  return (
    <section className="spalte eng kontakte">
      <input type="search" value={suche} placeholder="Name, Firma oder Adresse" aria-label="Menschen und Firmen suchen" onChange={(e) => setSuche(e.target.value)} />
      <p className="leise">Obtru füllt die Karten aus euren Gesprächen. Was aus Mails kommt, wartet auf dein Ja. Frag einfach: „Was muss ich über König wissen?“</p>
      {karten?.length === 0 && <p className="leer">{suche ? "Keine Karte gefunden." : "Noch keine Karten. Erzähl Obtru von deinen Kunden, Händlern und Partnern."}</p>}
      {karten && karten.length > 0 && (
        <div className="karte liste wegweiser">
          {karten.map((k) => (
            <button className="zeile" type="button" key={k.id} onClick={() => void zeige(k.id)}>
              <span><strong>{k.name}</strong>{unterzeile(k) && <span className="leise">{unterzeile(k)}</span>}</span>
              {k.vorschlaege > 0 ? <span className="chip gold">{k.vorschlaege} neu</span> : <span className="leise" aria-hidden="true">›</span>}
            </button>
          ))}
        </div>
      )}
    </section>
  );
}
