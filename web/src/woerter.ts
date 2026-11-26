/** Wie viele Wörter einer Antwort bei diesem Fortschritt schon gesprochen sind.
 *  Gerechnet wird nach Zeichen, weil lange Wörter länger dauern. */
export function gesprocheneWoerter(woerter: string[], fortschritt: number): number {
  const gesamt = woerter.reduce((summe, wort) => summe + wort.length + 1, 0);
  const ziel = gesamt * Math.max(0, Math.min(1, fortschritt));
  let bisher = 0;
  for (let i = 0; i < woerter.length; i++) {
    bisher += woerter[i].length + 1;
    if (bisher > ziel) return i;
  }
  return woerter.length;
}
