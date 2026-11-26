import { useEffect, useRef, useState } from "react";

type Eigenschaften = { fertig: (bild: Blob) => void; abbrechen: () => void; beschaeftigt: boolean };
type Rahmen = { links: number; oben: number; rechts: number; unten: number };

/** Der Ausschnitt um die gezeichneten Striche, mit etwas Rand. Leer, wenn nichts gezeichnet ist. */
export function ausschnitt(rahmen: Rahmen | null, breite: number, hoehe: number, rand = 8): Rahmen | null {
  if (!rahmen || rahmen.rechts - rahmen.links < 4 || rahmen.unten - rahmen.oben < 2) return null;
  return {
    links: Math.max(0, rahmen.links - rand), oben: Math.max(0, rahmen.oben - rand),
    rechts: Math.min(breite, rahmen.rechts + rand), unten: Math.min(hoehe, rahmen.unten + rand),
  };
}

/** Ein Feld zum Unterschreiben mit dem Finger. Das Bild geht nur in das Formular und wird nicht aufbewahrt. */
export function Unterschrift({ fertig, abbrechen, beschaeftigt }: Eigenschaften) {
  const flaeche = useRef<HTMLCanvasElement>(null);
  const zuletzt = useRef<{ x: number; y: number } | null>(null);
  const rahmen = useRef<Rahmen | null>(null);
  const [gezeichnet, setGezeichnet] = useState(false);

  useEffect(() => {
    const leinwand = flaeche.current!;
    const dichte = window.devicePixelRatio || 1;
    leinwand.width = leinwand.clientWidth * dichte;
    leinwand.height = leinwand.clientHeight * dichte;
    const stift = leinwand.getContext("2d")!;
    stift.scale(dichte, dichte);
    stift.lineWidth = 2.6;
    stift.lineCap = "round";
    stift.lineJoin = "round";
    stift.strokeStyle = "#1b2a6b";
  }, []);

  function punkt(ereignis: React.PointerEvent<HTMLCanvasElement>) {
    const kante = ereignis.currentTarget.getBoundingClientRect();
    return { x: ereignis.clientX - kante.left, y: ereignis.clientY - kante.top };
  }

  function merke(p: { x: number; y: number }) {
    const r = rahmen.current;
    rahmen.current = r ? { links: Math.min(r.links, p.x), oben: Math.min(r.oben, p.y), rechts: Math.max(r.rechts, p.x), unten: Math.max(r.unten, p.y) }
      : { links: p.x, oben: p.y, rechts: p.x, unten: p.y };
  }

  function beginne(ereignis: React.PointerEvent<HTMLCanvasElement>) {
    ereignis.currentTarget.setPointerCapture(ereignis.pointerId);
    zuletzt.current = punkt(ereignis);
    merke(zuletzt.current);
  }

  function ziehe(ereignis: React.PointerEvent<HTMLCanvasElement>) {
    if (!zuletzt.current) return;
    const stift = ereignis.currentTarget.getContext("2d")!;
    const jetzt = punkt(ereignis);
    stift.beginPath();
    stift.moveTo(zuletzt.current.x, zuletzt.current.y);
    stift.lineTo(jetzt.x, jetzt.y);
    stift.stroke();
    zuletzt.current = jetzt;
    merke(jetzt);
    setGezeichnet(true);
  }

  function loesche() {
    const leinwand = flaeche.current!;
    leinwand.getContext("2d")!.clearRect(0, 0, leinwand.width, leinwand.height);
    rahmen.current = null;
    setGezeichnet(false);
  }

  function uebernimm() {
    const leinwand = flaeche.current!;
    const teil = ausschnitt(rahmen.current, leinwand.clientWidth, leinwand.clientHeight);
    if (!teil) return;
    const dichte = leinwand.width / leinwand.clientWidth;
    const ziel = document.createElement("canvas");
    ziel.width = Math.round((teil.rechts - teil.links) * dichte);
    ziel.height = Math.round((teil.unten - teil.oben) * dichte);
    ziel.getContext("2d")!.drawImage(leinwand, teil.links * dichte, teil.oben * dichte, ziel.width, ziel.height, 0, 0, ziel.width, ziel.height);
    ziel.toBlob((bild) => bild && fertig(bild), "image/png");
  }

  return (
    <div className="unterschrift">
      <canvas ref={flaeche} aria-label="Hier mit dem Finger unterschreiben" onPointerDown={beginne} onPointerMove={ziehe}
        onPointerUp={() => (zuletzt.current = null)} onPointerCancel={() => (zuletzt.current = null)} />
      <span className="leise">Unterschreib mit dem Finger. Die Unterschrift kommt nur in dieses Formular und wird nicht aufbewahrt.</span>
      <div className="knopfreihe drei">
        <button type="button" onClick={abbrechen}>Abbrechen</button>
        <button type="button" onClick={loesche} disabled={!gezeichnet}>Löschen</button>
        <button className="haupt klein" type="button" disabled={!gezeichnet || beschaeftigt} onClick={uebernimm}>
          {beschaeftigt ? "Setze ein …" : "Einsetzen"}
        </button>
      </div>
    </div>
  );
}
