import { useEffect, useRef, useState } from "react";

import { frage, holeAnsicht } from "./server";

type Stand = { zustand: "startet" | "braucht_dich" | "fertig" | "fehler"; meldung: string; bild: boolean };
type Eigenschaften = { schluessel: string; portalId: string; name: string; fertig: (ok: boolean, meldung: string) => void };

/** Wo man im Bild getippt hat, von 0 bis 1, von oben links. */
export function stelleImBild(klickX: number, klickY: number, kante: { left: number; top: number; width: number; height: number }) {
  return { x: (klickX - kante.left) / kante.width, y: (klickY - kante.top) / kante.height };
}

/** Das Einloggen läuft auf dem Server. Braucht es einen Menschen, sieht man hier die echte Seite und tippt selbst. */
export function LiveAnmeldung({ schluessel, portalId, name, fertig }: Eigenschaften) {
  const [stand, setStand] = useState<Stand>({ zustand: "startet", meldung: "", bild: false });
  const [bild, setBild] = useState("");
  const [getippt, setGetippt] = useState<{ x: number; y: number } | null>(null);
  const [lupe, setLupe] = useState<{ x: number; y: number } | null>(null);
  const [text, setText] = useState("");
  const zuletzt = useRef("");
  const pfad = `/portale/${portalId}/anmeldung`;

  useEffect(() => {
    let aktiv = true;
    const takt = window.setInterval(() => {
      void frage<Stand>(pfad, { schluessel }).then((neu) => {
        if (!aktiv) return;
        setStand(neu);
        if (neu.zustand === "fertig" || neu.zustand === "fehler") {
          window.clearInterval(takt);
          fertig(neu.zustand === "fertig", neu.meldung);
        } else if (neu.zustand === "braucht_dich" && neu.bild) {
          void holeAnsicht(`${pfad}/bild`, schluessel).then((adresse) => {
            if (!aktiv) return URL.revokeObjectURL(adresse);
            if (zuletzt.current) URL.revokeObjectURL(zuletzt.current);
            zuletzt.current = adresse;
            setBild(adresse);
          }, () => undefined);
        }
      }, () => undefined);
    }, 900);
    return () => { aktiv = false; window.clearInterval(takt); if (zuletzt.current) URL.revokeObjectURL(zuletzt.current); };
  }, [pfad, schluessel, fertig]);

  function tippe(ereignis: React.MouseEvent<HTMLImageElement>) {
    // Die Kante gilt für das vergrößerte Bild, die Stelle stimmt also auch mit Lupe.
    const stelle = stelleImBild(ereignis.clientX, ereignis.clientY, ereignis.currentTarget.getBoundingClientRect());
    if (!lupe) return setLupe(stelle);          // erster Tipp: vergrößern, damit man das kleine Kästchen trifft
    setLupe(null);
    setGetippt(stelle);
    window.setTimeout(() => setGetippt(null), 1200);
    void frage(`${pfad}/klick`, { methode: "POST", daten: stelle, schluessel }).catch(() => undefined);
  }

  if (stand.zustand !== "braucht_dich") {
    return <span className="leise"><span className="punkt an" /> Ich melde mich bei {name} an …</span>;
  }
  return (
    <div className="liveanmeldung">
      <span className="gold">{stand.meldung}</span>
      <div className="livebild">
        {bild ? <img src={bild} alt={`Die Login-Seite von ${name}, live. Tippe dort, wo es dich braucht.`} onClick={tippe}
          style={lupe ? { transform: "scale(3)", transformOrigin: `${lupe.x * 100}% ${lupe.y * 100}%` } : undefined} />
          : <span className="leise">Lade das Bild …</span>}
        {getippt && !lupe && <span className="stelle" style={{ left: `${getippt.x * 100}%`, top: `${getippt.y * 100}%` }} />}
      </div>
      <span className="leise">{lupe ? "Jetzt genau auf die Stelle tippen." : "Im Bild vergrößert der erste Tipp, der zweite klickt. Mit „Weiter“ geht es weiter, wenn du fertig bist. Nach 3 Minuten breche ich ab."}</span>
      {lupe && <button className="schlicht links" type="button" onClick={() => setLupe(null)}>VERKLEINERN</button>}
      <form className="entwurfsfrage" onSubmit={(e) => {
        e.preventDefault();
        void frage(`${pfad}/text`, { methode: "POST", daten: { text }, schluessel }).catch(() => undefined);
        setText("");
      }}>
        <input value={text} type="password" autoComplete="off" aria-label="Eintippen" placeholder="Eintippen, z. B. PIN oder Anmeldelink"
          onChange={(e) => setText(e.target.value)} />
        <button type="submit" disabled={!text}>Eintippen</button>
      </form>
      <span className="leise">Was du hier eintippst, landet im Feld, das du zuletzt im Bild angetippt hast. Schickt dir das Portal einen Anmeldelink per Mail, kopier ihn hierher: Ich öffne ihn dann in meinem Browser. Ich halte nichts davon fest.</span>
      <div className="knopfreihe zwei">
        <button type="button" onClick={() => void frage(pfad, { methode: "DELETE", schluessel }).catch(() => undefined)}>Abbrechen</button>
        <button className="haupt klein" type="button" onClick={() => void frage(`${pfad}/weiter`, { methode: "POST", schluessel }).catch(() => undefined)}>
          Weiter
        </button>
      </div>
    </div>
  );
}
