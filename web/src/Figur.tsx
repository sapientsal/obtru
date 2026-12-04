import type { Ref } from "react";

/** Obtru als Figur (Entscheidung 045): ein freundliches Wesen mit Blatt, das zuhört, nachdenkt, spricht und sich freut.
 *  Über --pegel (0 bis 1) bewegt die Stimme den Mund. Die Figur ist zugleich das Zeichen von Obtru. */
type Eigenschaften = { groesse?: number | string; zustand?: string; bezug?: Ref<HTMLDivElement>; still?: boolean };

export function Figur({ groesse = 200, zustand = "ruht", bezug, still = false }: Eigenschaften) {
  return (
    <div className={`figur ${zustand}${still ? " still" : ""}`} style={{ width: groesse, height: groesse }} ref={bezug} aria-hidden="true">
      <svg viewBox="0 0 200 200" fill="none">
        <ellipse className="f-boden" cx="100" cy="186" rx="46" ry="7" />
        <g className="f-wellen"><circle cx="100" cy="106" r="84" /><circle cx="100" cy="106" r="96" /></g>
        <g className="f-koerper">
          <path className="f-blatt" d="M101 34c-2-16 8-27 24-28 1 15-8 26-24 28z" />
          <path className="f-stiel" d="M100 44c0-6 2-10 5-14" />
          <path className="f-leib" d="M100 38c40 0 66 28 66 70s-26 72-66 72-66-30-66-72 26-70 66-70z" />
          <path className="f-glanz" d="M62 76c8-14 22-22 38-23" />
          <circle className="f-wange" cx="62" cy="124" r="9" /><circle className="f-wange" cx="138" cy="124" r="9" />
          <g className="f-augen">
            <g className="f-auge"><ellipse cx="78" cy="102" rx="12" ry="15" /><circle className="f-pupille" cx="79" cy="104" r="6.5" /><circle className="f-licht" cx="81.5" cy="100.5" r="2" /></g>
            <g className="f-auge"><ellipse cx="122" cy="102" rx="12" ry="15" /><circle className="f-pupille" cx="123" cy="104" r="6.5" /><circle className="f-licht" cx="125.5" cy="100.5" r="2" /></g>
          </g>
          <g className="f-froh"><path d="M67 104q11-13 22 0" /><path d="M111 104q11-13 22 0" /></g>
          <path className="f-laecheln" d="M88 132q12 10 24 0" />
          <ellipse className="f-mund" cx="100" cy="134" rx="9" ry="7" />
        </g>
        <g className="f-denkt"><circle cx="150" cy="52" r="4" /><circle cx="164" cy="40" r="5.5" /><circle cx="181" cy="26" r="7.5" /></g>
      </svg>
    </div>
  );
}

export type AgentArt = "post" | "browser" | "schreib" | "recherche";
const LEIB: Record<AgentArt, JSX.Element> = {
  post: <><rect className="a-leib" x="12" y="20" width="56" height="46" rx="13" /><path className="a-strich" d="M14 28l26 20 26-20" /></>,
  browser: <><circle className="a-leib" cx="40" cy="43" r="27" /><path className="a-strich" d="M13 43h54M40 16c-13 9-13 45 0 54M40 16c13 9 13 45 0 54" /></>,
  schreib: <><path className="a-hut" d="M40 4l11 17H29z" /><rect className="a-leib" x="20" y="18" width="40" height="52" rx="14" /></>,
  recherche: <><circle className="a-leib" cx="40" cy="43" r="26" /><circle className="a-lupe" cx="50" cy="42" r="11" /><path className="a-lupe" d="M58 51l11 12" /></>,
};
const AUGEN: Record<AgentArt, [number, number, number]> = { post: [30, 50, 48], browser: [30, 50, 42], schreib: [32, 48, 42], recherche: [30, 50, 42] };

/** Ein Agent als kleine Figur. Jeder hat seine Form und Farbe; wer arbeitet, wippt, wer fertig ist, freut sich kurz. */
export function AgentFigur({ art, zustand = "bereit", groesse = 56 }: { art: string; zustand?: string; groesse?: number }) {
  const wer = (art in LEIB ? art : "post") as AgentArt;
  const [links, rechts, hoehe] = AUGEN[wer];
  return (
    <span className={`agentfigur ${wer} ${zustand}`} style={{ width: groesse, height: groesse }} aria-hidden="true">
      <svg viewBox="0 0 80 80" fill="none">
        <ellipse className="a-boden" cx="40" cy="75" rx="20" ry="3.5" />
        <g className="a-koerper">
          {LEIB[wer]}
          <g className="a-augen">
            <circle cx={links} cy={hoehe} r="5" /><circle cx={rechts} cy={hoehe} r="5" />
            <circle className="a-pupille" cx={links + 0.6} cy={hoehe + 0.8} r="2.4" /><circle className="a-pupille" cx={rechts + 0.6} cy={hoehe + 0.8} r="2.4" />
          </g>
          <g className="a-froh"><path d={`M${links - 5} ${hoehe + 1}q5-6 10 0`} /><path d={`M${rechts - 5} ${hoehe + 1}q5-6 10 0`} /></g>
          <path className="a-mund" d={`M${(links + rechts) / 2 - 4} ${hoehe + 10}q4 3.5 8 0`} />
        </g>
      </svg>
    </span>
  );
}
