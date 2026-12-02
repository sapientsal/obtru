/** Kern C: Jeder Zustand hat seine Bewegung.
 *
 *  Zuhören: Balken nehmen die Stimme auf. Denken: Lichtpunkte ziehen nach innen.
 *  Sprechen: Wellen laufen nach außen. Gerechnet wird in einem Feld von 200 x 200
 *  mit der Mitte bei 100, passend zu den Ringen des Kerns.
 */

export type Messpunkt = { zeit: number; pegel: number };
const MITTE = 100;
const GEDAECHTNIS = 2.5; // Sekunden, die sich der Kern an die Lautstärke erinnert

/** Hängt einen Messwert an und vergisst alles, was zu alt ist. */
export function merke(verlauf: Messpunkt[], zeit: number, pegel: number): void {
  verlauf.push({ zeit, pegel });
  while (verlauf.length > 0 && zeit - verlauf[0].zeit > GEDAECHTNIS) verlauf.shift();
}

/** Wie laut es vor `alter` Sekunden war. */
export function pegelVor(verlauf: Messpunkt[], jetzt: number, alter: number): number {
  const ziel = jetzt - alter;
  for (let i = verlauf.length - 1; i >= 0; i--) if (verlauf[i].zeit <= ziel) return verlauf[i].pegel;
  return verlauf.length ? verlauf[0].pegel : 0;
}

/** Sprechen: Jede Welle trägt die Lautstärke des Moments, in dem sie losgelaufen ist. */
export function wellen(t: number, pegelDamals: (alter: number) => number) {
  const dauer = 1.8;
  return Array.from({ length: 5 }, (_, i) => {
    const weg = (t / dauer + i / 5) % 1;
    const start = pegelDamals(weg * dauer);
    return { r: 40 + weg * 56, breite: 0.8 + start * 2.6, staerke: (1 - weg) * (0.12 + start * 0.88) };
  });
}

/** Zuhören: ein Kranz aus Balken, die mit der Stimme nach innen ausschlagen. */
export function balken(t: number, pegel: number, anzahl = 48) {
  return Array.from({ length: anzahl }, (_, i) => {
    const winkel = (i / anzahl) * Math.PI * 2 - Math.PI / 2;
    const anteil = Math.abs(Math.sin(i * 1.9 + t * 5.5)) * 0.6 + Math.abs(Math.sin(i * 0.7 - t * 3.1)) * 0.4;
    return { winkel, laenge: 2.5 + pegel * anteil * 26, staerke: 0.3 + pegel * anteil * 0.7 };
  });
}

/** Denken: Lichtpunkte ziehen auf Spiralen nach innen. */
export function punkte(t: number, anzahl = 16) {
  return Array.from({ length: anzahl }, (_, i) => {
    const weg = (t * 0.5 + i / anzahl) % 1;
    const winkel = i * 2.4 + weg * 4.2 + t * 0.4;
    const r = 90 - weg * 48;
    return { x: MITTE + r * Math.cos(winkel), y: MITTE + r * Math.sin(winkel), r: 0.9 + weg * 1.7, staerke: Math.sin(weg * Math.PI) * 0.95 };
  });
}

/** Zeichnet die Bewegung des aktuellen Zustands auf die Fläche im Kern. */
export function zeichne(leinwand: HTMLCanvasElement, zustand: string, t: number, pegel: number, verlauf: Messpunkt[]): void {
  const breite = leinwand.clientWidth;
  const dichte = Math.min(window.devicePixelRatio || 1, 3);
  if (leinwand.width !== Math.round(breite * dichte)) {
    leinwand.width = leinwand.height = Math.round(breite * dichte);
  }
  const stift = leinwand.getContext("2d");
  if (!stift || breite === 0) return;
  const mass = (breite * dichte) / 200;
  stift.setTransform(mass, 0, 0, mass, 0, 0);
  stift.clearRect(0, 0, 200, 200);
  stift.lineCap = "round";

  if (zustand === "spricht") {
    stift.strokeStyle = "#5b8dff";
    for (const welle of wellen(t, (alter) => pegelVor(verlauf, t, alter))) {
      stift.globalAlpha = Math.max(0, Math.min(1, welle.staerke));
      stift.lineWidth = welle.breite;
      stift.beginPath();
      stift.arc(MITTE, MITTE, welle.r, 0, Math.PI * 2);
      stift.stroke();
    }
  } else if (zustand === "hoert" || zustand === "bereit") {
    stift.strokeStyle = "#e6efff";
    stift.lineWidth = 2.2;
    for (const b of balken(t, pegel)) {
      stift.globalAlpha = Math.min(1, b.staerke);
      stift.beginPath();
      stift.moveTo(MITTE + 86 * Math.cos(b.winkel), MITTE + 86 * Math.sin(b.winkel));
      stift.lineTo(MITTE + (86 - b.laenge) * Math.cos(b.winkel), MITTE + (86 - b.laenge) * Math.sin(b.winkel));
      stift.stroke();
    }
  } else if (zustand === "denkt" || zustand === "verbindet") {
    stift.fillStyle = "#dbe8ff";
    for (const p of punkte(t)) {
      stift.globalAlpha = Math.max(0, p.staerke);
      stift.beginPath();
      stift.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      stift.fill();
    }
  }
  stift.globalAlpha = 1;
}
