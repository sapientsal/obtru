import { useCallback, useEffect, useState } from "react";

import { frage } from "./server";
import { vorWann } from "./texte";

type Rueckmeldung = { id: string; text: string; status: "neu" | "gesehen" | "erledigt"; notiz: string; erstellt_am: string };
const STATUS = { neu: "neu", gesehen: "wird geprüft", erledigt: "behoben" };

/** Was eine Rückmeldung gerade ist, in Worten für die Person. */
export function standText(r: Pick<Rueckmeldung, "status" | "notiz">): string {
  return r.notiz ? `${STATUS[r.status]}: ${r.notiz}` : STATUS[r.status];
}

/** Testphase (Entscheidung 047): was die Person Obtru als falsch gemeldet hat und was daraus wurde. Erscheint nur in der Testphase. */
export function Rueckmeldungen({ schluessel }: { schluessel: string }) {
  const [stand, setStand] = useState<{ testphase: boolean; liste: Rueckmeldung[] } | null>(null);
  const lade = useCallback(() => { frage<{ testphase: boolean; liste: Rueckmeldung[] }>("/rueckmeldungen", { schluessel }).then(setStand, () => undefined); }, [schluessel]);
  useEffect(lade, [lade]);
  if (!stand?.testphase) return null;
  return (
    <section className="karte spalte" aria-label="Testphase">
      <div className="kartenkopf"><span>Testphase: Rückmeldungen</span><span className="leise">{stand.liste.length}</span></div>
      <span className="leise">Sag Obtru im Gespräch, wenn etwas falsch war, etwa „Das war falsch“ oder „Ich meinte …“. Der Satz und die letzten Sätze davor gehen an die Entwicklung. In der Testphase kann die Entwicklung außerdem deine Gespräche mit Obtru nachlesen.</span>
      {stand.liste.map((r) => (
        <div className="belegzeile" key={r.id}>
          <span>{r.text}</span>
          <span className="leise">{standText(r)} · {vorWann(r.erstellt_am)}</span>
          <button type="button" className="schlicht" aria-label="Rückmeldung löschen"
            onClick={() => void frage(`/rueckmeldungen/${r.id}`, { methode: "DELETE", schluessel }).then(lade, lade)}>×</button>
        </div>
      ))}
    </section>
  );
}
