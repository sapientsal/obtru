import { frage } from "./server";

export type Rueckfrage = { id: string; art: "ja" | "text" | "uebergabe"; text: string; bereich: string };
export type Aufgabe = { id: string; text: string; stand: string; plan: string[]; schritte: string[]; liest: string; antwort: string; erledigt: boolean; rueckfrage: Rueckfrage | null };

/** In einem Satz, wie es um die Aufgabe im Chrome steht. */
export function aufgabenStand(aufgabe: Pick<Aufgabe, "stand" | "liest" | "erledigt" | "schritte">): string {
  if (aufgabe.stand === "fragt") return "Wartet auf deine Antwort.";
  if (aufgabe.stand === "laeuft") return aufgabe.liest ? `Arbeitet auf ${aufgabe.liest}, Schritt ${aufgabe.schritte.length + 1}.` : "Arbeitet …";
  if (aufgabe.stand === "gestoppt") return "Angehalten.";
  return aufgabe.erledigt ? "Erledigt." : "Nicht erledigt.";
}

/** Was Obtru gerade im Chrome erledigt: Stand, Rückfrage mit Ja und Nein, Anhalten. Ausführlich steht es in der Seitenleiste von Chrome. */
export function ChromeAufgabe({ aufgabe, schluessel, danach }: { aufgabe: Aufgabe; schluessel: string; danach: () => void }) {
  const laeuft = aufgabe.stand === "laeuft" || aufgabe.stand === "fragt";
  const sende = (weg: string, daten?: object) => frage(weg, { methode: "POST", daten, schluessel }).then(danach, danach);
  const offen = aufgabe.rueckfrage;
  return (
    <div className="spalte eng">
      <span><strong>Im Chrome:</strong> {aufgabe.text}</span>
      <span className="leise">{aufgabenStand(aufgabe)}{aufgabe.schritte.length > 0 && ` Zuletzt: ${aufgabe.schritte[aufgabe.schritte.length - 1]}`}</span>
      {offen && (
        <>
          <span>{offen.text}</span>
          {offen.art === "text"
            ? <span className="leise">Antworte in der Seitenleiste von Chrome oder im Gespräch.</span>
            : (
              <div className="knopfreihe zwei">
                <button className="haupt" type="button" onClick={() => void sende("/erweiterung/antwort", { wert: "ja", id: offen.id })}>{offen.art === "ja" ? "Ja" : "Erledigt, weiter"}</button>
                <button type="button" onClick={() => void sende("/erweiterung/antwort", { wert: "nein", id: offen.id })}>{offen.art === "ja" ? "Nein" : "Mache ich nicht"}</button>
              </div>
            )}
        </>
      )}
      {!laeuft && aufgabe.antwort && <span>{aufgabe.antwort}</span>}
      {laeuft && <button className="schlicht" type="button" onClick={() => void sende("/erweiterung/stopp")}>Anhalten</button>}
    </div>
  );
}
