import { type ReactNode, useEffect, useState } from "react";

export type Karte = { id: string; art: string; inhalt: ReactNode };

/** Welche Karte oben liegt: Die gemerkte bleibt, solange es sie gibt; sonst die an derselben Stelle, höchstens die letzte. */
export function obenauf(karten: { id: string }[], gemerkt: string | null, stelle: number): number {
  const wo = gemerkt ? karten.findIndex((k) => k.id === gemerkt) : -1;
  return wo >= 0 ? wo : Math.max(0, Math.min(stelle, karten.length - 1));
}

/** Der Ja-Stapel (Entscheidung 045): Was ein Ja braucht, liegt als Stapel da. Eine Karte oben, die nächsten schauen darunter hervor. */
export function Stapel({ karten, leer }: { karten: Karte[]; leer: ReactNode }) {
  const [gemerkt, setGemerkt] = useState<string | null>(null);
  const [stelle, setStelle] = useState(0);
  const nr = obenauf(karten, gemerkt, stelle);
  const oben = karten[nr];
  useEffect(() => { if (oben && oben.id !== gemerkt) { setGemerkt(oben.id); setStelle(nr); } }, [oben, gemerkt, nr]);
  const gehe = (zu: number) => { setStelle(zu); setGemerkt(karten[zu]?.id ?? null); };

  if (!oben) return <div className="stapel leer">{leer}</div>;
  return (
    <section className="stapel" aria-label="Braucht dein Ja">
      <div className="stapelkopf">
        <span className="etikett">Braucht dein Ja</span>
        {karten.length > 1 && (
          <span className="blaettern">
            <button type="button" aria-label="Vorige Karte" disabled={nr === 0} onClick={() => gehe(nr - 1)}>‹</button>
            <span>{nr + 1} von {karten.length}</span>
            <button type="button" aria-label="Nächste Karte" disabled={nr === karten.length - 1} onClick={() => gehe(nr + 1)}>›</button>
          </span>
        )}
      </div>
      <div className={`stapelkarten tiefe-${Math.min(2, karten.length - nr - 1)}`}>
        <div className="stapelkarte" key={oben.id}>
          <span className="stapelart">{oben.art}</span>
          {oben.inhalt}
        </div>
      </div>
    </section>
  );
}
