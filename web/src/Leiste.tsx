import { Figur } from "./Figur";

export type Reiter = "heute" | "aufgaben" | "agenten" | "gedaechtnis" | "mehr";

type Eigenschaften = { reiter: Reiter; waehle: (reiter: Reiter) => void; sprechen: () => void; zahl?: Partial<Record<Reiter, number>>; arbeitet?: boolean };

// Das Gedächtnis ist unter „Mehr“ zu finden; in der Leiste steht, was man oft braucht.
const FELDER: [Reiter, string][] = [["heute", "Heute"], ["aufgaben", "Aufgaben"], ["agenten", "Agenten"], ["mehr", "Mehr"]];

/** Die untere Leiste: vier Seiten und in der Mitte der Kern zum Sprechen. */
export function Leiste({ reiter, waehle, sprechen, zahl = {}, arbeitet = false }: Eigenschaften) {
  const feld = ([id, name]: [Reiter, string]) => (
    <button key={id} type="button" aria-current={reiter === id || (id === "mehr" && reiter === "gedaechtnis") ? "page" : undefined}
      onClick={() => waehle(id)}>
      {name}
      {(zahl[id] ?? 0) > 0 && <span className="zahl" aria-label={`${zahl[id]} warten auf dich`}>{zahl[id]}</span>}
    </button>
  );
  return (
    <nav className="leiste" aria-label="Hauptbereiche">
      {FELDER.slice(0, 2).map(feld)}
      <button className={`leistenkern ${arbeitet ? "arbeitet" : ""}`} type="button"
        aria-label={arbeitet ? "Mit Obtru sprechen. Obtru arbeitet gerade im Hintergrund." : "Mit Obtru sprechen"} onClick={sprechen}>
        <Figur groesse={50} zustand={arbeitet ? "denkt" : "ruht"} still={!arbeitet} />
      </button>
      {FELDER.slice(2).map(feld)}
    </nav>
  );
}
