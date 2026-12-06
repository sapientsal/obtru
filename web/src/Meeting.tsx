import { useCallback, useEffect, useRef, useState } from "react";

import type { Person } from "./Aufgabe";
import { Figur } from "./Figur";
import { Punkt, type MeetingPunkt } from "./Punkt";
import { frage } from "./server";
import { Stimme } from "./Stimme";

type Eintrag = {
  id: string; titel: string; art: string; status: "laeuft" | "wird_sortiert" | "bereit" | "freigegeben" | "fehler"; schritt: string | null;
  mitschrift: { wer: string; text: string }[]; punkte: MeetingPunkt[];
};
type Liste = { meetings: { id: string }[]; personen: Person[]; heute: string };
type Eigenschaften = {
  schluessel: string; id: string | null; bekannt?: string[];
  zurueck: () => void; zuAufgaben: () => void;
};

const GRUPPEN: [MeetingPunkt["art"], string, string][] = [
  ["entscheidung", "ENTSCHEIDUNG", "gruen"], ["aufgabe", "AUFGABEN", "gold"],
  ["vorschlag", "VORSCHLAG FÜR DIE FIRMA", ""], ["zusage", "ZUSAGE", ""],
];
const SUCHVERSUCHE = 10;

/** Ein Meeting: erst wird sortiert, dann liegt das Ergebnis zur Freigabe bereit. */
export function Meeting({ schluessel, id, bekannt = [], zurueck, zuAufgaben }: Eigenschaften) {
  const [nummer, setNummer] = useState(id);
  const [meeting, setMeeting] = useState<Eintrag | null>(null);
  const [rahmen, setRahmen] = useState<{ personen: Person[]; heute: string } | null>(null);
  const [meldung, setMeldung] = useState("");
  const [nichts, setNichts] = useState(false);
  const [sicher, setSicher] = useState(false);
  const versuche = useRef(0);

  const lade = useCallback(() => {
    frage<Liste>("/meetings", { schluessel }).then((liste) => {
      setRahmen({ personen: liste.personen, heute: liste.heute });
      if (nummer) return;
      // Nach dem Nacherzählen: auf das Meeting warten, das gerade neu entsteht.
      const neu = liste.meetings.find((m) => !bekannt.includes(m.id));
      if (neu) setNummer(neu.id);
      else if (++versuche.current >= SUCHVERSUCHE) setNichts(true);
    }, (grund: Error) => setMeldung(grund.message));
    if (nummer) frage<Eintrag>(`/meetings/${nummer}`, { schluessel }).then(setMeeting, (grund: Error) => setMeldung(grund.message));
  }, [schluessel, nummer, bekannt]);

  useEffect(lade, [lade]);
  const wartet = !nichts && (!meeting || meeting.status === "wird_sortiert");
  useEffect(() => {
    if (!wartet) return;
    const takt = window.setInterval(lade, 1500);
    return () => window.clearInterval(takt);
  }, [wartet, lade]);

  async function sende(pfad: string, methode: string, daten?: unknown) {
    setMeldung("");
    try {
      await frage(pfad, { methode, daten, schluessel });
    } catch (grund) {
      setMeldung(grund instanceof Error ? grund.message : "Das hat nicht geklappt");
    }
    lade();
  }

  const kopf = (text: string) => (
    <div className="kopfzeile"><span className="etikett">{text}</span><button className="schlicht" type="button" onClick={zurueck}>SCHLIESSEN</button></div>
  );

  if (nichts) {
    return (
      <main className="seite">{kopf("MEETING")}
        <h1 className="links">Ich habe nichts gehört</h1>
        <p className="leise">Es ist kein Bericht angekommen. Versuch es noch einmal oder tippe den Bericht ein.</p>
      </main>
    );
  }
  if (meeting?.status === "laeuft" && rahmen) {
    return (
      <main className="seite">{kopf("MEETING · NICHT BEENDET")}
        <h1 className="links">Dieses Meeting wurde nicht beendet</h1>
        <p className="leise">Die Verbindung ist vermutlich abgerissen. Was bis dahin mitgeschrieben wurde, ist gespeichert.</p>
        {meldung && <p className="fehler" role="alert">{meldung}</p>}
        <button className="haupt breit" type="button" onClick={() => void sende(`/meetings/${meeting.id}/abschliessen`, "POST")}>Jetzt sortieren</button>
        <button className="breit gefahr" type="button" onClick={() => void sende(`/meetings/${meeting.id}`, "DELETE").then(zurueck)}>Löschen</button>
      </main>
    );
  }
  if (meeting?.status === "wird_sortiert" && !meeting.schritt && rahmen) {
    return (
      <main className="seite">{kopf("MEETING · UNTERBROCHEN")}
        <h1 className="links">Das Sortieren wurde unterbrochen</h1>
        <p className="leise">Die Mitschrift ist gespeichert. Ich kann sie noch einmal sortieren.</p>
        {meldung && <p className="fehler" role="alert">{meldung}</p>}
        <button className="haupt breit" type="button" onClick={() => void sende(`/meetings/${meeting.id}/nochmal`, "POST")}>Noch einmal sortieren</button>
        <button className="breit gefahr" type="button" onClick={() => void sende(`/meetings/${meeting.id}`, "DELETE").then(zurueck)}>Löschen</button>
      </main>
    );
  }
  if (!meeting || !rahmen || meeting.status === "wird_sortiert") {
    return (
      <main className="seite">{kopf("MEETING · WIRD SORTIERT")}
        <Figur groesse={132} />
        <p className="hinweis" role="status">{meeting?.schritt === "stimmen" ? "OBTRU TRENNT DIE STIMMEN" : "OBTRU SORTIERT"}</p>
        <p className="leise mitte">{meldung || "Ich lese die Mitschrift und ziehe heraus, was entschieden wurde, wer was erledigt und was zugesagt ist. Nach einem langen Meeting kann das ein paar Minuten dauern. Du kannst die Seite schließen, das Ergebnis wartet dann unter Heute."}</p>
      </main>
    );
  }

  const basis = `/meetings/${meeting.id}`;
  const offen = meeting.status === "bereit";
  const stimmen = [...new Set(meeting.mitschrift.map((z) => z.wer).filter((wer) => /^Stimme \d+$/.test(wer)))];
  const zeige = (p: MeetingPunkt) => (
    <Punkt key={p.id + p.text + p.faellig_am + p.fuer?.id} punkt={p} heute={rahmen.heute} personen={rahmen.personen} offen={offen}
      aendere={(pid, daten) => sende(`${basis}/punkte/${pid}`, "PATCH", daten)} streiche={(pid) => sende(`${basis}/punkte/${pid}`, "DELETE")} />
  );

  return (
    <main className="seite meeting">
      {kopf(`MEETING · ${meeting.status === "freigegeben" ? "FREIGEGEBEN" : meeting.status === "fehler" ? "FEHLER" : "SORTIERT"}`)}
      <h1 className="links">{offen ? "Das habe ich mitgenommen" : meeting.titel || "Meeting"}</h1>
      {offen && <p className="leise">{meeting.titel ? `${meeting.titel}. ` : ""}Nichts davon gilt, bevor du es freigibst. Tippe an, was nicht stimmt.</p>}
      {meeting.status === "freigegeben" && <p className="leise">Freigegeben. Die Punkte stehen jetzt in den Aufgaben und im Gedächtnis.</p>}
      {meeting.status === "fehler" && (
        <>
          <p className="fehler">Das Sortieren hat nicht geklappt. Die Mitschrift ist gespeichert.</p>
          <button className="haupt breit" type="button" onClick={() => void sende(`${basis}/nochmal`, "POST")}>Noch einmal sortieren</button>
        </>
      )}
      {meldung && <p className="fehler" role="alert">{meldung}</p>}

      {GRUPPEN.map(([art, titel, farbe]) => {
        const passend = meeting.punkte.filter((p) => p.art === art);
        if (passend.length === 0) return null;
        return (
          <section className="spalte eng" key={art}>
            <h2 className={`etikett ${farbe}`}>{titel} · {passend.length}</h2>
            {passend.map(zeige)}
          </section>
        );
      })}
      {offen && meeting.punkte.length === 0 && <p className="leer">Ich habe nichts gefunden, das festgehalten werden müsste.</p>}

      {stimmen.length > 0 && meeting.status !== "freigegeben" && (
        <section className="spalte eng">
          <h2 className="etikett">WER IST WER?</h2>
          {stimmen.map((stimme) => (
            <Stimme key={stimme} stimme={stimme} personen={rahmen.personen}
              beispiel={meeting.mitschrift.find((z) => z.wer === stimme)?.text ?? ""}
              benenne={(daten) => sende(`${basis}/stimme`, "POST", { stimme, ...daten })} />
          ))}
        </section>
      )}

      <details className="mitschrift">
        <summary>Mitschrift ansehen</summary>
        {meeting.mitschrift.map((zeile, nr) => <p key={nr}><strong>{zeile.wer}</strong>{zeile.text}</p>)}
      </details>

      {offen ? (
        <div className="knopfreihe zwei unten">
          <button type="button" className={sicher ? "gefahr" : ""}
            onClick={() => (sicher ? void sende(basis, "DELETE").then(zurueck) : setSicher(true))}>{sicher ? "Wirklich verwerfen?" : "Verwerfen"}</button>
          <button className="haupt" type="button" disabled={meeting.punkte.length === 0} onClick={() => void sende(`${basis}/freigeben`, "POST")}>Alles freigeben</button>
        </div>
      ) : (
        <div className="knopfreihe zwei unten">
          <button type="button" className={sicher ? "gefahr" : ""}
            onClick={() => (sicher ? void sende(basis, "DELETE").then(zurueck) : setSicher(true))}>{sicher ? "Wirklich löschen?" : "Meeting löschen"}</button>
          <button className="haupt" type="button" onClick={zuAufgaben}>Zu den Aufgaben</button>
        </div>
      )}
    </main>
  );
}
