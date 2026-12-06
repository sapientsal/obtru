import { useCallback, useEffect, useState } from "react";

import { frage, holeAnsicht } from "./server";

export type TerminVorschlag = {
  id: string; aktion: "anlegen" | "aendern" | "absagen"; titel: string; beginn: string; ende: string; ganztag: boolean; ort: string;
  teilnehmer: string[]; notiz: string; bezug_titel: string; kalender: "outlook" | "google" | "datei";
  ueberschneidungen: { titel: string; beginn: string; ende: string }[]; status: "wartet" | "eingetragen" | "verworfen" | "fehler";
  fehler: string; wann: string;
};

const ART = { anlegen: "Neuer Termin", aendern: "Termin verschieben", absagen: "Termin absagen" };
const KALENDER = { outlook: "Outlook", google: "Google Kalender", datei: "als Datei" };

/** Was auf dem Knopf für das Ja steht. */
export function jaText(v: Pick<TerminVorschlag, "aktion" | "kalender">): string {
  if (v.kalender === "datei") return "In Kalender übernehmen";
  return v.aktion === "absagen" ? "Ja, absagen" : v.aktion === "aendern" ? "Ja, verschieben" : "Ja, eintragen";
}

/** Für das Feld zum Ändern der Zeit: 2026-12-04T10:00 aus einem Zeitstempel. */
export const alsFeld = (zeit: string) => zeit.slice(0, 16);

type Eigenschaften = { schluessel: string; nur?: string; zahl?: (n: number) => void };

/** Terminvorschläge, die auf das Ja warten: auf der Übersicht alle, im Gespräch der eben vorgeschlagene (nur). */
export function TerminVorschlaege({ schluessel, nur, zahl }: Eigenschaften) {
  const [liste, setListe] = useState<TerminVorschlag[]>([]);
  const [aendern, setAendern] = useState<{ id: string; beginn: string; ende: string } | null>(null);
  const [meldung, setMeldung] = useState<Record<string, string>>({});
  const [arbeitet, setArbeitet] = useState<string | null>(null);

  const lade = useCallback(() => {
    frage<{ vorschlaege: TerminVorschlag[] }>("/termine", { schluessel }).then((stand) => {
      setListe(stand.vorschlaege);
      zahl?.(stand.vorschlaege.filter((v) => v.status === "wartet").length);
    }, () => undefined);
  }, [schluessel, zahl]);
  useEffect(lade, [lade]);

  async function tue(id: string, arbeit: () => Promise<string>) {
    setArbeitet(id);
    try {
      setMeldung((alt) => ({ ...alt, [id]: "" }));
      const text = await arbeit();
      setMeldung((alt) => ({ ...alt, [id]: text }));
    } catch (grund) {
      setMeldung((alt) => ({ ...alt, [id]: grund instanceof Error ? grund.message : "Das hat nicht geklappt." }));
    }
    setArbeitet(null);
    lade();
  }

  async function uebernehmen(v: TerminVorschlag): Promise<string> {
    const adresse = await holeAnsicht(`/termine/${v.id}/datei`, schluessel);
    const link = document.createElement("a");
    link.href = adresse;
    link.download = `termin-${v.beginn.slice(0, 10)}.ics`;
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(adresse), 5000);
    return "Die Kalenderdatei ist geladen. Öffne sie, dann übernimmt dein Kalender den Termin.";
  }

  const zeigen = liste.filter((v) => (nur ? v.id === nur : v.status === "wartet" || v.status === "fehler"));
  const erledigt = nur ? liste.find((v) => v.id === nur && v.status !== "wartet" && v.status !== "fehler") : undefined;
  if (erledigt) {
    return <div className="karte terminkarte erledigt"><strong>{erledigt.status === "eingetragen" ? "Erledigt" : "Verworfen"}: {erledigt.titel}</strong>
      <span className="leise">{erledigt.wann}</span></div>;
  }
  return (
    <>
      {zeigen.map((v) => (
        <div className={`karte terminkarte${v.ueberschneidungen.length ? " warnung" : ""}`} key={v.id}>
          <span className="bereichsname gold">{ART[v.aktion]} · {KALENDER[v.kalender]}</span>
          <strong className="termintitel">{v.titel}</strong>
          <span className="terminwann">{v.wann}{v.ort ? ` · ${v.ort}` : ""}</span>
          {v.aktion === "aendern" && v.bezug_titel && <span className="leise">vorher: {v.bezug_titel}</span>}
          {v.teilnehmer.length > 0 && <span className="leise">Einladung an {v.teilnehmer.join(", ")}</span>}
          {v.ueberschneidungen.map((t) => (
            <span className="dringend" key={t.titel + t.beginn}>Überschneidet sich mit „{t.titel}“ um {t.beginn.slice(11, 16)}</span>
          ))}
          {v.status === "fehler" && <span className="fehler">Hat nicht geklappt: {v.fehler}</span>}
          {aendern?.id === v.id ? (
            <form className="zeitwahl" onSubmit={(e) => {
              e.preventDefault();
              void tue(v.id, async () => {
                await frage(`/termine/${v.id}`, { methode: "PUT", schluessel, daten: { beginn: aendern.beginn, ende: aendern.ende } });
                setAendern(null);
                return "";
              });
            }}>
              <label>Beginn<input type="datetime-local" value={aendern.beginn} onChange={(e) => setAendern({ ...aendern, beginn: e.target.value })} /></label>
              <label>Ende<input type="datetime-local" value={aendern.ende} onChange={(e) => setAendern({ ...aendern, ende: e.target.value })} /></label>
              <div className="knopfreihe zwei">
                <button type="button" onClick={() => setAendern(null)}>Abbrechen</button>
                <button className="haupt klein" type="submit">Speichern</button>
              </div>
            </form>
          ) : (
            <div className="knopfreihe drei">
              <button type="button" disabled={arbeitet === v.id} onClick={() => void tue(v.id, async () => {
                await frage(`/termine/${v.id}/nein`, { methode: "POST", schluessel });
                return "Verworfen.";
              })}>Nein</button>
              {v.aktion !== "absagen" ? (
                <button type="button" onClick={() => setAendern({ id: v.id, beginn: alsFeld(v.beginn), ende: alsFeld(v.ende) })}>Zeit ändern</button>
              ) : <span />}
              <button className="haupt klein" type="button" disabled={arbeitet === v.id} onClick={() => void tue(v.id, async () => {
                if (v.kalender === "datei") return uebernehmen(v);
                await frage(`/termine/${v.id}/ja`, { methode: "POST", schluessel });
                return v.aktion === "absagen" ? "Abgesagt." : "Eingetragen.";
              })}>{arbeitet === v.id ? "…" : jaText(v)}</button>
            </div>
          )}
          {meldung[v.id] && <span className="leise" role="status">{meldung[v.id]}</span>}
        </div>
      ))}
    </>
  );
}
