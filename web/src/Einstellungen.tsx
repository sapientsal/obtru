import { useEffect, useState } from "react";

import { frage } from "./server";
import { Stimmen } from "./Stimmen";

export type Wahl = {
  kopf: string; stimme: string; modell: string; voreilig: boolean; laufend: boolean;
  schwelleEnde: number; schwelleFrueh: number;
};
export const STANDARD: Wahl = {
  kopf: "claude", stimme: "", modell: "", voreilig: true, laufend: true, schwelleEnde: 0.7, schwelleFrueh: 0.4,
};

type Uebersicht = {
  zuhoeren: { bereit: boolean };
  sprechen: { bereit: boolean; modelle: string[] };
  koepfe: { name: string; bereit: boolean }[];
};
type Stimme = { id: string; name: string; sprache: string };

const KOEPFE: Record<string, string> = { claude: "Claude (schnell)", openai: "OpenAI (zum Vergleich)" };
const MODELLE: Record<string, string> = { eleven_flash_v2_5: "Schnell", eleven_v4_turbo: "Neu und ausdrucksstark" };
const komma = (wert: number) => wert.toFixed(2).replace(".", ",");

type Eigenschaften = { schluessel: string; wahl: Wahl; aendere: (teil: Partial<Wahl>) => void; laeuft: boolean };

/** Womit Obtru zuhört, denkt und spricht, und was er über dich weiß. */
export function Einstellungen({ schluessel, wahl, aendere, laeuft }: Eigenschaften) {
  const [uebersicht, setUebersicht] = useState<Uebersicht | null>(null);
  const [stimmen, setStimmen] = useState<Stimme[]>([]);
  const [lage, setLage] = useState("");
  const [lageStand, setLageStand] = useState("");

  useEffect(() => {
    frage<Uebersicht>("/sprache/anbieter", { schluessel }).then(setUebersicht, () => undefined);
    frage<Stimme[]>("/sprache/stimmen", { schluessel }).then(setStimmen, () => undefined);
    frage<{ text: string }>("/sprache/lage", { schluessel }).then((antwort) => setLage(antwort.text), () => undefined);
  }, [schluessel]);

  async function speichereLage() {
    setLageStand("");
    try {
      await frage("/sprache/lage", { methode: "PUT", daten: { text: lage }, schluessel });
      setLageStand("Gespeichert. Gilt ab dem nächsten Start.");
    } catch (grund) {
      setLageStand(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
  }

  const frueh = Math.min(wahl.schwelleFrueh, wahl.schwelleEnde);

  return (
    <>
      <section className="spalte eng">
        {laeuft && <p className="leise">Änderungen gelten ab dem nächsten Start des Gesprächs.</p>}
        <div className="karte">
          <label>Gesprächskopf
            <select value={wahl.kopf} onChange={(e) => aendere({ kopf: e.target.value })}>
              {(uebersicht?.koepfe ?? [{ name: "claude", bereit: true }]).map((k) => (
                <option key={k.name} value={k.name} disabled={!k.bereit}>
                  {KOEPFE[k.name] ?? k.name}{k.bereit ? "" : " (Schlüssel fehlt)"}
                </option>
              ))}
            </select>
          </label>
          <label>Stimme
            <select value={wahl.stimme} onChange={(e) => aendere({ stimme: e.target.value })}>
              <option value="">Erste Stimme im Konto</option>
              {stimmen.map((s) => <option key={s.id} value={s.id}>{s.name}{s.sprache ? ` (${s.sprache})` : ""}</option>)}
            </select>
          </label>
          <Stimmen schluessel={schluessel} uebernommen={(id, name) => {
            setStimmen((bisher) => [{ id, name, sprache: "de" }, ...bisher.filter((s) => s.id !== id)]);
            aendere({ stimme: id });
          }} />
          <label>Art der Stimme
            <select value={wahl.modell} onChange={(e) => aendere({ modell: e.target.value })}>
              {(uebersicht?.sprechen.modelle ?? [""]).map((m) => <option key={m} value={m}>{MODELLE[m] ?? (m || "Standard")}</option>)}
            </select>
          </label>
          <label className="haken">
            <input type="checkbox" checked={wahl.laufend} onChange={(e) => aendere({ laufend: e.target.checked })} />
            Stimme laufend starten, statt auf den fertigen Satz zu warten
          </label>
          <label>Satzende erkennen: {komma(wahl.schwelleEnde)}
            <input type="range" min={0.5} max={0.9} step={0.05} value={wahl.schwelleEnde}
              onChange={(e) => aendere({ schwelleEnde: Number(e.target.value) })} />
            <span className="leise">Links: antwortet schneller, fällt dir bei Denkpausen eher ins Wort. Rechts: wartet länger ab.</span>
          </label>
          <label className="haken">
            <input type="checkbox" checked={wahl.voreilig} onChange={(e) => aendere({ voreilig: e.target.checked })} />
            Antwort schon vorbereiten, wenn das Satzende wahrscheinlich ist
          </label>
          {wahl.voreilig && (
            <label>Früh vorbereiten ab: {komma(frueh)}
              <input type="range" min={0.3} max={0.9} step={0.05} value={frueh}
                onChange={(e) => aendere({ schwelleFrueh: Number(e.target.value) })} />
              <span className="leise">Links: denkt früher mit, verwirft öfter umsonst (kostet etwas mehr). Rechts: denkt später mit.</span>
            </label>
          )}
          {uebersicht && (!uebersicht.zuhoeren.bereit || !uebersicht.sprechen.bereit) && (
            <p className="fehler">Es fehlt ein Schlüssel für Zuhören oder Sprechen in Coolify.</p>
          )}
        </div>
      </section>
      <section className="spalte eng">
        <h2 className="etikett">WAS OBTRU ÜBER DICH WEISS (TEST)</h2>
        <textarea value={lage} onChange={(e) => setLage(e.target.value)} rows={8} maxLength={6000}
          aria-label="Deine Lage" placeholder="Wer du bist, woran du arbeitest, was diese Woche ansteht, worauf du wartest." />
        <button type="button" onClick={() => void speichereLage()}>Speichern</button>
        {lageStand && <p className="leise" role="status">{lageStand}</p>}
      </section>
    </>
  );
}
