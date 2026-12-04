import { useCallback, useEffect, useState } from "react";

import { Archiv } from "./Archiv";
import { Aufraeumen, type Aufraeumvorschlag } from "./Aufraeumen";
import { Aussprache } from "./Aussprache";
import { Kontakte } from "./Kontakte";
import { Pruefsatz } from "./Pruefsatz";
import { Eintrag, type GedaechtnisEintrag } from "./Eintrag";
import { frage } from "./server";
import { vorWann } from "./texte";

type Stand = {
  ich: GedaechtnisEintrag[]; firma: GedaechtnisEintrag[]; vorschlaege: GedaechtnisEintrag[]; frueher?: GedaechtnisEintrag[];
  arten: { ich: Record<string, string>; firma: Record<string, string> };
  kennenlernen: { themen: { id: string; titel: string; erledigt: boolean }[]; erledigt: number; anzahl: number; naechstes: string | null };
  darf_entscheiden: boolean; lernt: boolean; aufraeumen?: Aufraeumvorschlag[]; chronik?: { id: string; name: string; text: string }[];
};
type Eigenschaften = { schluessel: string; kennenlernen: () => void; sprechen: () => void };

/** Was Obtru über dich und die Firma weiß. Gefüllt über das Gespräch, hier lesbar und änderbar. */
export function Gedaechtnis({ schluessel, kennenlernen, sprechen }: Eigenschaften) {
  const [stand, setStand] = useState<Stand | null>(null);
  const [reiter, setReiter] = useState<"ich" | "firma" | "menschen" | "gespraeche">("ich");
  const [meldung, setMeldung] = useState("");

  const lade = useCallback(() => {
    frage<Stand>("/gedaechtnis", { schluessel }).then(setStand, (grund: Error) => setMeldung(grund.message));
  }, [schluessel]);

  useEffect(lade, [lade]);
  useEffect(() => {
    if (!stand?.lernt) return;
    const takt = window.setInterval(lade, 2500);
    return () => window.clearInterval(takt);
  }, [stand?.lernt, lade]);

  async function sende(pfad: string, methode: string, daten?: unknown) {
    setMeldung("");
    try {
      await frage(pfad, { methode, daten, schluessel });
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
    lade();
  }
  const aendere = (id: string, text: string) => sende(`/gedaechtnis/${id}`, "PATCH", { text });
  const loesche = (id: string) => sende(`/gedaechtnis/${id}`, "DELETE");
  const beende = (id: string) => sende(`/gedaechtnis/${id}/beenden`, "POST");

  if (!stand) return <main className="seite mitleiste"><p className="leise">{meldung || "Lade …"}</p></main>;

  const woche = Date.now() - 7 * 24 * 3600 * 1000;
  const neue = [...stand.ich, ...stand.firma].filter((e) => new Date(e.erstellt_am).getTime() > woche).length;
  const k = stand.kennenlernen;
  const offen = (bereich: string) => {
    const zahl = (stand.aufraeumen ?? []).filter((v) => v.bereich === bereich).length;
    return zahl > 0 ? ` · ${zahl}` : "";
  };
  const eintraege = reiter === "ich" ? stand.ich : reiter === "firma" ? stand.firma : [];
  const arten = reiter === "ich" || reiter === "firma" ? stand.arten[reiter] : {};

  return (
    <main className="seite mitleiste">
      <div className="kopfzeile">
        <span className="etikett">{neue === 1 ? "1 NEUER EINTRAG" : `${neue} NEUE EINTRÄGE`} DIESE WOCHE</span>
      </div>
      <h1 className="links">Gedächtnis</h1>
      <div className="reiter vier" role="tablist">
        <button type="button" role="tab" aria-selected={reiter === "ich"} onClick={() => setReiter("ich")}>Ich{offen("ich")}</button>
        <button type="button" role="tab" aria-selected={reiter === "firma"} onClick={() => setReiter("firma")}>
          Firma{stand.vorschlaege.length + (stand.aufraeumen ?? []).filter((v) => v.bereich === "firma").length > 0
            ? ` · ${stand.vorschlaege.length + (stand.aufraeumen ?? []).filter((v) => v.bereich === "firma").length}` : ""}
        </button>
        <button type="button" role="tab" aria-selected={reiter === "menschen"} onClick={() => setReiter("menschen")}>Menschen</button>
        <button type="button" role="tab" aria-selected={reiter === "gespraeche"} onClick={() => setReiter("gespraeche")}>Gespräche</button>
      </div>
      {reiter === "gespraeche" && <Archiv schluessel={schluessel} />}
      {reiter === "menschen" && <Kontakte schluessel={schluessel} />}
      {(reiter === "ich" || reiter === "firma") && (<>

      <button className="sprechkarte" type="button" onClick={reiter === "ich" ? kennenlernen : sprechen}>
        <span className="mikro" aria-hidden="true">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <rect x="9" y="3" width="6" height="11" rx="3" /><path d="M5 11a7 7 0 0 0 14 0" /><path d="M12 18v3" />
          </svg>
        </span>
        <span>
          <strong>{reiter === "firma" ? "Etwas für die Firma festhalten" : k.erledigt === 0 ? "Kennenlernen beginnen" : k.naechstes ? "Kennenlernen fortsetzen" : "Mir etwas Neues erzählen"}</strong>
          <span className="leise">{reiter === "firma" ? "Erzähl es mir, ich lege es zur Freigabe vor" : "Ich stelle dir ein paar Fragen und merke mir das Wichtige"}</span>
        </span>
      </button>

      {stand.lernt && <p className="lernt" role="status"><span className="punkt an" />Obtru sortiert gerade, was er gelernt hat …</p>}
      {meldung && <p className="fehler" role="alert">{meldung}</p>}

      {reiter === "ich" && (
        <div className="karte">
          <div className="kartenkopf"><span>Kennenlernen</span><span className="etikett gold">{k.erledigt} VON {k.anzahl} THEMEN</span></div>
          <div className="balkenleiste" aria-hidden="true">{k.themen.map((t) => <span key={t.id} className={t.erledigt ? "voll" : ""} />)}</div>
          <span className="leise">{k.naechstes ? `Als Nächstes: ${k.naechstes}` : "Alle Themen haben Einträge. Erzähl mir jederzeit mehr."}</span>
        </div>
      )}

      {reiter === "firma" && stand.vorschlaege.length > 0 && (
        <section className="spalte eng">
          <h2 className="gruppe">{stand.darf_entscheiden ? "Wartet auf dein Ja" : "Wartet auf die Leitung"}</h2>
          {stand.vorschlaege.map((v) => (
            <div className="karte vorschlag" key={v.id}>
              <div className="kartenkopf"><span className="gold">Vorschlag{v.von ? ` von ${v.von}` : ""}</span><span className="leise">{arten[v.art] ?? v.art}</span></div>
              <p>{v.text}</p>
              {stand.darf_entscheiden ? (
                <div className="knopfreihe zwei">
                  <button type="button" onClick={() => void sende(`/gedaechtnis/${v.id}/entscheiden`, "POST", { ja: false })}>Nicht übernehmen</button>
                  <button className="haupt klein" type="button" onClick={() => void sende(`/gedaechtnis/${v.id}/entscheiden`, "POST", { ja: true })}>Gilt ab jetzt</button>
                </div>
              ) : v.aenderbar && <button type="button" onClick={() => void loesche(v.id)}>Vorschlag zurückziehen</button>}
            </div>
          ))}
        </section>
      )}

      <Aufraeumen vorschlaege={(stand.aufraeumen ?? []).filter((v) => v.bereich === reiter)}
        entscheide={(id, antwort) => void sende(`/gedaechtnis/aufraeumen/${id}`, "POST", { antwort })} />

      {Object.entries(arten).map(([art, titel]) => {
        const passend = eintraege.filter((e) => e.art === art);
        if (passend.length === 0) return null;
        return (
          <section className="spalte eng" key={art}>
            <h2 className="gruppe">{titel}</h2>
            {passend.map((e) => <Eintrag key={e.id + e.geaendert_am} eintrag={e} aendere={aendere} loesche={loesche} beende={beende} />)}
          </section>
        );
      })}

      {eintraege.length === 0 && !(reiter === "firma" && stand.vorschlaege.length > 0) && (
        <p className="leer">{reiter === "ich"
          ? "Noch weiß ich nichts über dich. Tippe oben auf das Mikrofon, dann lernen wir uns kennen."
          : "Für die Firma ist noch nichts festgehalten. Regeln und Entscheidungen erscheinen hier, sobald die Leitung sie bestätigt hat."}</p>
      )}
      {(stand.frueher ?? []).some((e) => arten[e.art]) && (
        <details className="frueher">
          <summary>Früher: was nicht mehr gilt</summary>
          {(stand.frueher ?? []).filter((e) => arten[e.art]).map((e) => (
            <div className="frueherzeile" key={e.id}>
              <span>{e.text}</span>
              <span className="leise">{e.abgeloest ? "geändert" : "beendet"} {e.galt_bis ? vorWann(e.galt_bis) : ""} · {e.quelle || "ohne Quelle"}
                {e.wiederherstellbar && <>{" "}<button className="schlicht" type="button" onClick={() => void sende(`/gedaechtnis/${e.id}/wiederherstellen`, "POST")}>Wieder gültig</button></>}</span>
            </div>
          ))}
        </details>
      )}
      {reiter === "ich" && (stand.chronik ?? []).length > 0 && (
        <details className="frueher">
          <summary>Chronik: was in den Monaten wichtig war</summary>
          {(stand.chronik ?? []).map((monat) => (
            <div className="frueherzeile" key={monat.id}>
              <span><strong>{monat.name}</strong></span>
              <span>{monat.text}</span>
              <span className="leise"><button className="schlicht" type="button" onClick={() => void sende(`/gedaechtnis/chronik/${monat.id}`, "DELETE")}>Diesen Monat vergessen</button></span>
            </div>
          ))}
        </details>
      )}
      {reiter === "ich" && stand.darf_entscheiden && <Pruefsatz schluessel={schluessel} />}
      {reiter === "ich" && stand.darf_entscheiden && <Pruefsatz schluessel={schluessel} art="sprache" />}
      {reiter === "ich" && stand.darf_entscheiden && <Pruefsatz schluessel={schluessel} art="browser" />}
      <p className="leise fuss">Alles hier kannst du ändern, beenden oder vergessen lassen. Geändertes bleibt unter „Früher“ sichtbar.</p>
      </>)}
      <Aussprache schluessel={schluessel} />
    </main>
  );
}
