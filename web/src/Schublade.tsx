import type { ReactNode } from "react";

/** Ein Blatt, das von unten hochfährt. Für alles, was man nur gelegentlich braucht. */
export function Schublade({ offen, titel, schliesse, children }: {
  offen: boolean; titel: string; schliesse: () => void; children: ReactNode;
}) {
  return (
    <div className={`schublade ${offen ? "offen" : ""}`} aria-hidden={!offen}>
      <button className="schleier" type="button" aria-label="Schließen" tabIndex={offen ? 0 : -1} onClick={schliesse} />
      <div className="blatt" role="dialog" aria-label={titel}>
        <div className="kopfzeile">
          <span className="etikett">{titel.toUpperCase()}</span>
          <button className="schlicht" type="button" tabIndex={offen ? 0 : -1} onClick={schliesse}>SCHLIESSEN</button>
        </div>
        {offen && children}
      </div>
    </div>
  );
}
