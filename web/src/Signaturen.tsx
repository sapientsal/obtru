import { useEffect, useState } from "react";

import { frage } from "./server";

export type Signatur = { postfach: string; name: string; dienst: "outlook" | "gmail"; status: "offen" | "keine" | "vorschlag" | "bestaetigt" | "aus"; text: string; html: string };

/** Was unter einer Signatur steht: ob sie angehängt wird, auf das Ja wartet oder fehlt. */
export function signaturLage(s: Pick<Signatur, "status" | "dienst">): string {
  const programm = s.dienst === "outlook" ? "Outlook" : "Gmail";
  if (s.status === "bestaetigt") return "Hängt an jeder Mail, die ich aus diesem Postfach für dich sende.";
  if (s.status === "vorschlag") return `Das habe ich am Ende deiner eigenen Mails aus ${programm} gefunden. Soll ich es so anhängen?`;
  if (s.status === "aus") return "Ausgeschaltet. Meine Mails gehen ohne Signatur hinaus.";
  if (s.status === "keine") return `In deinen letzten gesendeten Mails habe ich keine Signatur gefunden. Richte sie in ${programm} ein, sende eine Mail von dort und lass mich noch einmal nachsehen.`;
  return `Ich kann deine Signatur samt Logo aus deinen eigenen gesendeten Mails in ${programm} ablesen.`;
}

/** Die Signaturen der Postfächer eines Dienstes: ansehen, aus den eigenen Mails ablesen lassen, bestätigen oder ausschalten. */
export function Signaturen({ schluessel, dienst }: { schluessel: string; dienst: "outlook" | "gmail" }) {
  const [liste, setListe] = useState<Signatur[]>([]);
  const [beschaeftigt, setBeschaeftigt] = useState("");
  const [meldung, setMeldung] = useState("");
  const lade = () => frage<{ signaturen: Signatur[] }>("/post/signaturen", { schluessel }).then((a) => setListe(a.signaturen), () => undefined);
  useEffect(() => { void lade(); }, [schluessel]);  // eslint-disable-line react-hooks/exhaustive-deps
  const eigene = liste.filter((s) => s.dienst === dienst);
  if (eigene.length === 0) return null;

  async function tue(s: Signatur, pfad: string, daten?: unknown) {
    setBeschaeftigt(s.postfach);
    setMeldung("");
    try {
      const neu = await frage<Signatur>(`/post/signaturen/${s.postfach}${pfad}`, { methode: "POST", daten, schluessel });
      setListe((bisher) => bisher.map((alt) => (alt.postfach === neu.postfach ? neu : alt)));
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
    setBeschaeftigt("");
  }

  return (
    <div className="spalte eng">
      {eigene.map((s) => {
        const da = s.status === "vorschlag" || s.status === "bestaetigt" || s.status === "aus";
        const wartet = beschaeftigt === s.postfach;
        return (
          <div className="spalte eng postfachzeile" key={s.postfach}>
            <span><strong>Signatur</strong>{eigene.length > 1 && <span className="leise"> {s.name}</span>}</span>
            <span className="leise">{signaturLage(s)}</span>
            {da && s.html && (
              <iframe className="signaturbild" title={`Signatur ${s.name}`} sandbox="" srcDoc={`<body style="margin:8px;font-family:Arial,sans-serif;font-size:13px;background:#fff;color:#000">${s.html}</body>`} />
            )}
            <div className="knopfreihe">
              {s.status === "vorschlag" && <button className="haupt klein" type="button" disabled={wartet} onClick={() => void tue(s, "", { an: true })}>Ja, so anhängen</button>}
              {s.status === "aus" && <button className="haupt klein" type="button" disabled={wartet} onClick={() => void tue(s, "", { an: true })}>Wieder anhängen</button>}
              {(s.status === "vorschlag" || s.status === "bestaetigt") && <button type="button" disabled={wartet} onClick={() => void tue(s, "", { an: false })}>Ohne Signatur senden</button>}
              <button type="button" disabled={wartet} onClick={() => void tue(s, "/erkennen")}>{wartet ? "Ich sehe nach …" : da ? "Neu ablesen" : "Signatur ablesen"}</button>
            </div>
          </div>
        );
      })}
      {meldung && <span className="fehler">{meldung}</span>}
    </div>
  );
}
