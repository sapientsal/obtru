import type { ReactNode, Ref } from "react";

/** Eine Schicht des Kerns. Jede dreht sich als eigenes Bild, damit der Browser
 *  sie flüssig bewegen kann, auch wenn die Seite gerade beschäftigt ist. */
function Schicht({ klasse, children }: { klasse: string; children: ReactNode }) {
  return (
    <svg className={`schicht ${klasse}`} viewBox="0 0 200 200" fill="none" aria-hidden="true">
      {children}
    </svg>
  );
}

type Eigenschaften = {
  groesse?: number | string; zustand?: string; bezug?: Ref<HTMLDivElement>;
  /** Fläche für die Bewegung je Zustand (Balken, Lichtpunkte, Wellen). */
  leinwand?: Ref<HTMLCanvasElement>;
};

/** Der lebende Kern. Über die Größe --pegel (0 bis 1) reagiert er auf die Stimme. */
export function Kern({ groesse = 204, zustand = "ruht", bezug, leinwand }: Eigenschaften) {
  return (
    <div className={`kern ${zustand} ${leinwand ? "lebt" : ""}`} style={{ width: groesse, height: groesse }} ref={bezug}>
      <div className="kern-schein" />
      <Schicht klasse="ring-a">
        <circle cx="100" cy="100" r="90" stroke="#3A3320" strokeWidth="1.5" strokeDasharray="2 10" />
        <circle cx="100" cy="10" r="2.5" fill="#F2B544" />
      </Schicht>
      <Schicht klasse="ring-b">
        <circle cx="100" cy="100" r="74" stroke="#F2B544" strokeWidth="2" strokeLinecap="round" strokeDasharray="84 381" />
        <circle cx="100" cy="100" r="74" stroke="#8A6A22" strokeWidth="2" strokeLinecap="round" strokeDasharray="30 435" strokeDashoffset="-230" />
      </Schicht>
      <Schicht klasse="ring-c">
        <circle cx="100" cy="100" r="60" stroke="#6B5219" strokeWidth="4" strokeDasharray="3 8" />
      </Schicht>
      {leinwand && <canvas className="kern-wirkung" ref={leinwand} aria-hidden="true" />}
      <Schicht klasse="kern-rand">
        <circle cx="100" cy="100" r="49" stroke="#2A2412" strokeWidth="1" />
      </Schicht>
      <div className="kern-puls">
        <Schicht klasse="kern-herz">
          <defs>
            <radialGradient id="kern-glut" cx="50%" cy="45%" r="55%">
              <stop offset="0%" stopColor="#FFE3A3" />
              <stop offset="45%" stopColor="#F2B544" />
              <stop offset="100%" stopColor="#5A3F0C" />
            </radialGradient>
          </defs>
          <circle cx="100" cy="100" r="38" fill="url(#kern-glut)" />
        </Schicht>
      </div>
    </div>
  );
}
