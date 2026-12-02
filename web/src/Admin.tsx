import { useCallback, useEffect, useState } from "react";

import { Anbieter } from "./Anbieter";
import { Einladen } from "./Einladen";
import { Grenzen } from "./Grenzen";
import { type AdminFirma, frage } from "./server";
import { Kosten } from "./Kosten";
import { datum, dollar, mitGrenze, STATUS } from "./texte";

type Eigenschaften = { schluessel: string; abgemeldet: (grund?: string) => void };

const minuten = (zahl: number) => `${zahl.toLocaleString("de-DE")} Min.`;

/** Admin-Seite: alle Firmen mit Verbrauch, Kosten und Modulen. Sperren per Knopf. */
export function Admin({ schluessel, abgemeldet }: Eigenschaften) {
  const [firmen, setFirmen] = useState<AdminFirma[] | null>(null);
  const [fehler, setFehler] = useState("");
  const [ohnePasswort, setOhnePasswort] = useState(false);

  useEffect(() => {
    frage<{ ohne_passwort: boolean }>("/admin/zugang").then((zugang) => setOhnePasswort(zugang.ohne_passwort), () => undefined);
  }, []);

  const lade = useCallback(() => {
    frage<AdminFirma[]>("/admin/firmen", { schluessel }).then(setFirmen, (grund: Error) =>
      abgemeldet(grund.message),
    );
  }, [schluessel, abgemeldet]);

  useEffect(lade, [lade]);

  async function setze(firma: AdminFirma, status: string) {
    setFehler("");
    try {
      await frage(`/admin/firmen/${firma.id}/status`, { methode: "POST", daten: { status }, schluessel });
    } catch (grund) {
      setFehler(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
    lade();
  }

  async function abmelden() {
    await frage("/admin/abmelden", { methode: "POST", schluessel }).catch(() => undefined);
    abgemeldet();
  }

  return (
    <main className="seite breit">
      <div className="kopfzeile">
        <span className="etikett">OBTRU ADMIN · {firmen?.length ?? 0} FIRMEN</span>
        <button className="schlicht" type="button" onClick={() => void abmelden()}>ABMELDEN</button>
      </div>
      <h1>Firmen</h1>
      {ohnePasswort && (
        <p className="fehler" role="alert">
          Diese Seite hat noch kein Passwort. Trag in Coolify beim Server die Variable OBTRU_ADMIN_PASSWORT ein (mindestens 12 Zeichen)
          und starte den Server neu. Danach kommt man nur noch mit dem Passwort hierher.
        </p>
      )}
      {fehler && <p className="fehler" role="alert">{fehler}</p>}
      <Anbieter schluessel={schluessel} />
      <div className="raster">
        {(firmen ?? []).map((firma) => {
          const v = firma.verbrauch;
          const gesperrt = firma.status === "gesperrt";
          return (
            <article className="karte" key={firma.id}>
              <div className="kartenkopf">
                <span>{firma.name}</span>
                <span className={`marke ${firma.zugang_erlaubt ? "gut" : "schlecht"}`}>
                  {STATUS[firma.status] ?? firma.status}
                </span>
              </div>
              {!firma.zugang_erlaubt && <p className="fehler">{firma.zugang_grund}</p>}
              <dl className="werte">
                <dt>Läuft ab</dt><dd>{firma.laeuft_ab_am ? datum(firma.laeuft_ab_am) : "kein Ablauf"}</dd>
                <dt>Konten</dt><dd>{firma.konten}</dd>
                <dt>Sprache (Monat)</dt>
                <dd className={v.sprachminuten.bewertung}>{mitGrenze(v.sprachminuten.wert, v.sprachminuten.grenze, minuten)}</dd>
                <dt>KI-Aufrufe (Monat)</dt>
                <dd className={v.ki_aufrufe.bewertung}>{mitGrenze(v.ki_aufrufe.wert, v.ki_aufrufe.grenze)}</dd>
                <dt>Kosten (Monat)</dt>
                <dd className={v.kosten_cent.bewertung}>{mitGrenze(v.kosten_cent.wert, v.kosten_cent.grenze, dollar)}</dd>
                <dt>Module</dt><dd>{firma.module.length ? firma.module.join(", ") : "noch keine"}</dd>
              </dl>
              <div className="knopfreihe zwei">
                <label className="wahl">
                  <span className="etikett">STATUS</span>
                  <select value={firma.status} onChange={(e) => void setze(firma, e.target.value)}>
                    {Object.entries(STATUS).map(([wert, text]) => <option key={wert} value={wert}>{text}</option>)}
                  </select>
                </label>
                <button type="button" className={gesperrt ? "" : "gefahr"}
                  onClick={() => void setze(firma, gesperrt ? "aktiv" : "gesperrt")}>
                  {gesperrt ? "Entsperren" : "Sperren"}
                </button>
              </div>
              <Grenzen key={`${v.sprachminuten.grenze}-${v.ki_aufrufe.grenze}-${v.kosten_cent.grenze}`} schluessel={schluessel} firma={firma} geaendert={lade} />
            </article>
          );
        })}
      </div>
      <Einladen schluessel={schluessel} geaendert={lade} testfirmen={(firmen ?? []).filter((f) => f.testfirma)} />
      <Kosten schluessel={schluessel} />
    </main>
  );
}
