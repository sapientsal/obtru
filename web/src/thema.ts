/** Hell oder dunkel (Entscheidung 045). Die Wahl bleibt auf dem Gerät gemerkt; ohne Wahl ist Obtru hell. */
export type Thema = "hell" | "dunkel";
const NAME = "obtru-thema";

export function liesThema(speicher: Pick<Storage, "getItem"> | undefined = globalThis.localStorage): Thema {
  try {
    return speicher?.getItem(NAME) === "dunkel" ? "dunkel" : "hell";
  } catch {
    return "hell";
  }
}

/** Legt das Thema an das Wurzelelement und merkt es. Die Farben stehen in stil.css. */
export function setzeThema(thema: Thema, merken = true): void {
  document.documentElement.dataset.thema = thema;
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", thema === "dunkel" ? "#171412" : "#f3ede2");
  if (!merken) return;
  try {
    globalThis.localStorage?.setItem(NAME, thema);
  } catch { /* privates Fenster: Dann gilt die Wahl nur bis zum Neuladen. */ }
}

export const anderes = (thema: Thema): Thema => (thema === "hell" ? "dunkel" : "hell");
