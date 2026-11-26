/** Der lebende Kern aus dem Entwurf. Noch ohne Funktion. */
export function Kern({ groesse = 204 }: { groesse?: number }) {
  return (
    <svg aria-hidden="true" width={groesse} height={groesse} viewBox="0 0 200 200" fill="none">
      <defs>
        <radialGradient id="kern-glut" cx="50%" cy="45%" r="55%">
          <stop offset="0%" stopColor="#FFE3A3" />
          <stop offset="45%" stopColor="#F2B544" />
          <stop offset="100%" stopColor="#5A3F0C" />
        </radialGradient>
      </defs>
      <g className="kern-mitte ring-a">
        <circle cx="100" cy="100" r="90" stroke="#3A3320" strokeWidth="1.5" strokeDasharray="2 10" />
        <circle cx="100" cy="10" r="2.5" fill="#F2B544" />
      </g>
      <g className="kern-mitte ring-b">
        <circle cx="100" cy="100" r="74" stroke="#F2B544" strokeWidth="2" strokeLinecap="round" strokeDasharray="84 381" />
        <circle cx="100" cy="100" r="74" stroke="#8A6A22" strokeWidth="2" strokeLinecap="round" strokeDasharray="30 435" strokeDashoffset="-230" />
      </g>
      <g className="kern-mitte ring-c">
        <circle cx="100" cy="100" r="60" stroke="#6B5219" strokeWidth="4" strokeDasharray="3 8" />
      </g>
      <circle cx="100" cy="100" r="49" stroke="#2A2412" strokeWidth="1" />
      <circle className="kern-mitte kern-herz" cx="100" cy="100" r="38" fill="url(#kern-glut)" />
    </svg>
  );
}
