/**
 * Calm, flat illustrated scenery for the Investing Road (drawn inside its 1000 x 1420 SVG).
 * Top to bottom: garden (basics) → lakes (research) → desert (stay safe, build & test) → mountains (graduate).
 * Scenery sits on the left and right edges so the road and its label cards stay clear. No animation.
 */

const Z = { garden: [0, 430], lakes: [430, 935], desert: [935, 1170], mountains: [1170, 1420] } as const

function Tree({ x, y, s = 1, tone = 0 }: { x: number; y: number; s?: number; tone?: number }) {
  const greens = [
    ['#8fcf7e', '#6fb862'],
    ['#7fc46f', '#5aa852'],
    ['#9ad68b', '#76bf68'],
    ['#6aa864', '#4f9150'],
    ['#5e9c5c', '#467f47'],
  ][tone % 5]
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`}>
      <ellipse cx="0" cy="34" rx="20" ry="5" fill="#0f2e22" opacity=".08" />
      <g className="rl-sway" style={{ animationDelay: `${-(x % 7)}s` }}>
        <rect x="-3" y="12" width="6" height="22" rx="2" fill="#9a7b58" />
        <circle cx="-9" cy="6" r="14" fill={greens[1]} />
        <circle cx="9" cy="4" r="15" fill={greens[0]} />
        <circle cx="0" cy="-9" r="15" fill={greens[0]} />
        <circle cx="-4" cy="-12" r="5" fill="#ffffff" opacity=".18" />
      </g>
    </g>
  )
}

function Flowers({ x, y }: { x: number; y: number }) {
  const pts = [
    [0, 0, '#f9a8d4'],
    [10, 6, '#fde68a'],
    [-9, 7, '#fbcfe8'],
    [4, 12, '#fcd34d'],
    [-2, -6, '#fda4af'],
  ] as const
  return (
    <g transform={`translate(${x} ${y})`}>
      <ellipse cx="0" cy="12" rx="20" ry="5" fill="#a9d99b" />
      {pts.map(([dx, dy, c], i) => (
        <circle key={i} cx={dx} cy={dy} r="3.2" fill={c} />
      ))}
    </g>
  )
}

function Reeds({ x, y, flip = false }: { x: number; y: number; flip?: boolean }) {
  const f = flip ? -1 : 1
  return (
    <g transform={`translate(${x} ${y}) scale(${f} 1)`}>
      <g
        className="rl-sway rl-sway-reed"
        style={{ animationDelay: `${-(x % 5)}s` }}
        stroke="#6f9f6a"
        strokeWidth="2"
        strokeLinecap="round"
      >
        <path d="M0 0 C 2 -14 6 -22 4 -34" fill="none" />
        <path d="M6 0 C 9 -10 13 -18 15 -26" fill="none" />
        <path d="M-5 0 C -6 -10 -4 -18 -8 -24" fill="none" />
        <ellipse cx="4" cy="-37" rx="2.2" ry="6" fill="#9a7b58" stroke="none" />
        <ellipse cx="15" cy="-29" rx="2" ry="5" fill="#9a7b58" stroke="none" />
      </g>
    </g>
  )
}

function Ripples({ x, y, w = 40 }: { x: number; y: number; w?: number }) {
  return (
    <g
      className="rl-drift"
      style={{ animationDelay: `${-(y % 6)}s` }}
      stroke="#ffffff"
      strokeWidth="2"
      strokeLinecap="round"
      fill="none"
      opacity=".75"
    >
      <path d={`M${x} ${y} q ${w / 4} -5 ${w / 2} 0 t ${w / 2} 0`} />
      <path d={`M${x + 12} ${y + 12} q ${w / 6} -4 ${w / 3} 0 t ${w / 3} 0`} opacity=".7" />
    </g>
  )
}

function Cactus({ x, y, s = 1 }: { x: number; y: number; s?: number }) {
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`} fill="#7fae78">
      <ellipse cx="0" cy="40" rx="18" ry="4" fill="#0f2e22" opacity=".08" />
      <rect x="-7" y="-20" width="14" height="60" rx="7" />
      <rect x="-22" y="2" width="10" height="24" rx="5" />
      <rect x="-22" y="20" width="18" height="9" rx="4.5" />
      <rect x="12" y="-6" width="10" height="22" rx="5" />
      <rect x="4" y="10" width="18" height="9" rx="4.5" />
      <path d="M-2 -14 v40 M3 -14 v40" stroke="#6b9a65" strokeWidth="1.2" opacity=".6" />
    </g>
  )
}

function Pine({ x, y, s = 1 }: { x: number; y: number; s?: number }) {
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`}>
      <rect x="-2.5" y="22" width="5" height="10" fill="#7a5e44" />
      <g className="rl-sway" style={{ animationDelay: `${-(x % 6)}s` }}>
        <path d="M0 -26 L16 2 H-16 Z" fill="#5f9a72" />
        <path d="M0 -12 L19 22 H-19 Z" fill="#4f8a63" />
      </g>
    </g>
  )
}

function Cloud({ x, y, s = 1 }: { x: number; y: number; s?: number }) {
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`} fill="#ffffff">
      <ellipse cx="0" cy="0" rx="34" ry="12" />
      <circle cx="-12" cy="-8" r="13" />
      <circle cx="10" cy="-12" r="16" />
    </g>
  )
}

export default function RoadLandscape() {
  return (
    <g aria-hidden>
      <defs>
        <linearGradient id="rl-garden" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#eef8e8" />
          <stop offset="1" stopColor="#e2f2da" />
        </linearGradient>
        <linearGradient id="rl-lakes" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#e2f2da" />
          <stop offset=".12" stopColor="#e6f3f8" />
          <stop offset="1" stopColor="#e3f0f6" />
        </linearGradient>
        <linearGradient id="rl-desert" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#e9f1ef" />
          <stop offset=".18" stopColor="#faf1dd" />
          <stop offset="1" stopColor="#f6e8cc" />
        </linearGradient>
        <linearGradient id="rl-mount" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#f6e8cc" />
          <stop offset=".25" stopColor="#eeedf5" />
          <stop offset="1" stopColor="#e6e4f1" />
        </linearGradient>
        <filter id="rl-soft" x="-50%" y="-200%" width="200%" height="500%">
          <feGaussianBlur stdDeviation="10" />
        </filter>
        <linearGradient id="rl-water" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#b9def1" />
          <stop offset="1" stopColor="#a5d3ec" />
        </linearGradient>
      </defs>

      {/* zone backgrounds */}
      <rect x="0" y={Z.garden[0]} width="1000" height={Z.garden[1] - Z.garden[0]} fill="url(#rl-garden)" />
      <rect x="0" y={Z.lakes[0]} width="1000" height={Z.lakes[1] - Z.lakes[0]} fill="url(#rl-lakes)" />
      <rect x="0" y={Z.desert[0]} width="1000" height={Z.desert[1] - Z.desert[0]} fill="url(#rl-desert)" />
      <rect x="0" y={Z.mountains[0]} width="1000" height={Z.mountains[1] - Z.mountains[0]} fill="url(#rl-mount)" />

      {/* soft clouds drifting slowly across */}
      <g className="rl-cloud" opacity=".9">
        <Cloud x={220} y={60} />
      </g>
      <g className="rl-cloud rl-cloud-slow" opacity=".75">
        <Cloud x={640} y={140} s={0.8} />
      </g>
      <g className="rl-cloud" style={{ animationDelay: '-30s' }} opacity=".85">
        <Cloud x={300} y={1185} s={0.9} />
      </g>

      {/* ---------- garden: meadow edges, trees, flower beds ---------- */}
      <path d="M0 0 H150 C 120 90 175 190 120 300 C 95 350 110 400 70 430 H0 Z" fill="#d3ecc7" />
      <path d="M1000 0 H860 C 890 110 835 200 880 300 C 900 350 890 400 930 430 H1000 Z" fill="#d3ecc7" />
      {/* forest back row (darker, smaller, packed) */}
      {[
        [18, 30],
        [92, 28],
        [140, 70],
        [12, 150],
        [150, 120],
        [70, 200],
        [160, 300],
        [12, 330],
        [130, 400],
      ].map(([x, y], i) => (
        <Tree key={`fl${i}`} x={x} y={y} s={0.85} tone={3 + (i % 2)} />
      ))}
      {[
        [990, 25],
        [905, 30],
        [860, 95],
        [985, 140],
        [850, 220],
        [990, 210],
        [865, 310],
        [990, 330],
      ].map(([x, y], i) => (
        <Tree key={`fr${i}`} x={x} y={y} s={0.85} tone={3 + (i % 2)} />
      ))}
      <Pine x={120} y={255} s={0.9} />
      <Pine x={20} y={395} s={0.85} />
      <Pine x={880} y={420} s={0.85} />
      <Pine x={975} y={385} s={0.8} />
      <Tree x={55} y={70} s={1.15} />
      <Tree x={105} y={150} tone={1} />
      <Tree x={45} y={245} s={1.25} tone={2} />
      <Tree x={95} y={345} s={0.95} />
      <Tree x={940} y={60} s={1.2} tone={1} />
      <Tree x={895} y={165} />
      <Tree x={950} y={270} s={1.1} tone={2} />
      <Tree x={905} y={370} s={0.9} tone={1} />
      <Flowers x={150} y={215} />
      <Flowers x={175} y={395} />
      <Flowers x={850} y={240} />
      <Flowers x={835} y={345} />

      {/* streams: narrow at the source, widening as they reach the lakes; faint glints drift down */}
      <g fill="none" strokeLinecap="round">
        <path d="M70 300 C 95 340 40 370 70 410 C 95 445 60 470 75 500" stroke="#a9d6ec" strokeWidth="3" />
        <path
          d="M70 300 C 95 340 40 370 70 410 C 95 445 60 470 75 500"
          pathLength={100}
          stroke="#a9d6ec"
          strokeWidth="5"
          strokeDasharray="75 100"
          strokeDashoffset={-25}
        />
        <path
          d="M70 300 C 95 340 40 370 70 410 C 95 445 60 470 75 500"
          pathLength={100}
          stroke="#a9d6ec"
          strokeWidth="7"
          strokeDasharray="45 100"
          strokeDashoffset={-55}
        />
        <path
          d="M70 300 C 95 340 40 370 70 410 C 95 445 60 470 75 500"
          pathLength={100}
          stroke="#a9d6ec"
          strokeWidth="9.5"
          strokeDasharray="20 100"
          strokeDashoffset={-80}
        />
        <path
          className="rl-flow rl-flow-soft"
          d="M70 300 C 95 340 40 370 70 410 C 95 445 60 470 75 500"
          stroke="#ffffff"
          strokeWidth="1.2"
          strokeDasharray="4 26"
          opacity=".55"
        />
        <path d="M935 290 C 905 330 960 365 930 405 C 905 440 945 470 930 510" stroke="#a9d6ec" strokeWidth="3" />
        <path
          d="M935 290 C 905 330 960 365 930 405 C 905 440 945 470 930 510"
          pathLength={100}
          stroke="#a9d6ec"
          strokeWidth="5"
          strokeDasharray="75 100"
          strokeDashoffset={-25}
        />
        <path
          d="M935 290 C 905 330 960 365 930 405 C 905 440 945 470 930 510"
          pathLength={100}
          stroke="#a9d6ec"
          strokeWidth="7"
          strokeDasharray="45 100"
          strokeDashoffset={-55}
        />
        <path
          d="M935 290 C 905 330 960 365 930 405 C 905 440 945 470 930 510"
          pathLength={100}
          stroke="#a9d6ec"
          strokeWidth="9.5"
          strokeDasharray="20 100"
          strokeDashoffset={-80}
        />
        <path
          className="rl-flow rl-flow-soft"
          d="M935 290 C 905 330 960 365 930 405 C 905 440 945 470 930 510"
          stroke="#ffffff"
          strokeWidth="1.2"
          strokeDasharray="4 26"
          opacity=".55"
        />
      </g>

      {/* ---------- lakes: calm water on both sides ---------- */}
      <path
        d="M0 470 C 110 470 185 540 170 620 C 158 690 200 770 150 840 C 120 885 60 900 0 905 Z"
        fill="url(#rl-water)"
      />
      <path
        d="M0 500 C 80 505 135 555 128 615 C 120 680 150 760 110 820 C 85 855 40 870 0 872 Z"
        fill="#c9e7f5"
        opacity=".7"
        className="rl-shimmer"
      />
      <path
        d="M1000 495 C 890 500 820 570 838 650 C 852 720 812 800 860 860 C 890 895 950 910 1000 912 Z"
        fill="url(#rl-water)"
      />
      <path
        d="M1000 525 C 920 530 868 585 878 645 C 888 705 860 780 898 835 C 920 865 965 878 1000 880 Z"
        fill="#c9e7f5"
        opacity=".7"
        className="rl-shimmer"
      />
      <g
        className="rl-flow rl-flow-slow"
        fill="none"
        stroke="#ffffff"
        strokeWidth="2"
        strokeLinecap="round"
        strokeDasharray="22 30"
        opacity=".7"
      >
        <path d="M60 520 C 120 560 135 610 115 660 C 95 720 140 770 100 830" />
        <path d="M25 540 C 75 600 85 660 70 720 C 60 780 80 830 40 870" />
        <path d="M945 540 C 885 580 865 630 885 690 C 905 750 870 800 905 860" />
        <path d="M980 560 C 925 620 915 680 935 740 C 950 800 930 840 965 880" />
      </g>
      <Ripples x={40} y={560} w={60} />
      <Ripples x={70} y={700} w={50} />
      <Ripples x={30} y={800} w={40} />
      <Ripples x={890} y={590} w={55} />
      <Ripples x={910} y={730} w={50} />
      <Ripples x={880} y={830} w={40} />
      <Reeds x={168} y={640} />
      <Reeds x={150} y={845} />
      <Reeds x={838} y={660} flip />
      <Reeds x={862} y={868} flip />
      <Tree x={190} y={480} s={0.8} tone={2} />
      <Tree x={815} y={470} s={0.85} />

      {/* ---------- desert: dunes, cacti, rocks ---------- */}
      <path d="M0 1010 C 90 975 170 1010 230 1060 C 180 1080 90 1095 0 1100 Z" fill="#f0dcb0" />
      <path d="M0 1110 C 110 1080 200 1110 260 1150 L 0 1170 Z" fill="#ead2a2" />
      <path d="M1000 990 C 900 965 830 1000 780 1045 C 840 1070 920 1080 1000 1085 Z" fill="#f0dcb0" />
      <path d="M1000 1095 C 890 1070 810 1100 760 1140 L 1000 1170 Z" fill="#ead2a2" />
      <path d="M40 1035 q 40 -14 80 0" stroke="#e2c891" strokeWidth="2" fill="none" />
      <path d="M880 1020 q 40 -12 80 0" stroke="#e2c891" strokeWidth="2" fill="none" />
      <Cactus x={70} y={1030} s={1} />
      <Cactus x={180} y={1080} s={0.75} />
      <Cactus x={925} y={1035} s={1.1} />
      <ellipse cx="830" cy="1120" rx="16" ry="9" fill="#c9b79a" />
      <ellipse cx="848" cy="1126" rx="9" ry="6" fill="#d8c8ab" />
      <ellipse cx="120" cy="1140" rx="13" ry="7" fill="#c9b79a" />

      {/* desert wind: thin sand streaks drifting across */}
      <g stroke="#e0c58e" strokeWidth="2" strokeLinecap="round" fill="none">
        <path className="rl-wind" d="M30 1060 h70 M60 1072 h40" />
        <path className="rl-wind" style={{ animationDelay: '-2s' }} d="M860 1110 h70 M890 1122 h45" />
        <path className="rl-wind" style={{ animationDelay: '-4s' }} d="M200 1150 h60" />
      </g>

      {/* ---------- mountains: layered peaks, snow, pines ---------- */}
      <path d="M0 1420 V1265 L80 1195 L150 1250 L235 1175 L320 1270 L380 1235 L420 1300 V1420 Z" fill="#cfcbe3" />
      <path d="M1000 1420 V1255 L925 1190 L850 1245 L770 1170 L690 1265 L625 1230 L585 1300 V1420 Z" fill="#cfcbe3" />
      <path d="M80 1195 L102 1214 L92 1219 L80 1210 L66 1220 L60 1213 Z" fill="#ffffff" />
      <path d="M235 1175 L260 1200 L248 1205 L236 1194 L222 1206 L214 1198 Z" fill="#ffffff" />
      <path d="M770 1170 L795 1196 L783 1201 L771 1190 L757 1202 L749 1194 Z" fill="#ffffff" />
      <path d="M925 1190 L945 1208 L935 1213 L925 1204 L912 1213 L906 1206 Z" fill="#ffffff" />
      <path d="M0 1420 V1330 L110 1280 L210 1340 L300 1300 L380 1360 L430 1420 Z" fill="#b8b2d6" />
      <path d="M1000 1420 V1320 L890 1275 L800 1335 L710 1300 L630 1365 L580 1420 Z" fill="#b8b2d6" />
      <Pine x={45} y={1355} s={0.9} />
      <Pine x={150} y={1380} s={1.05} />
      <Pine x={270} y={1395} s={0.85} />
      <Pine x={960} y={1360} s={0.95} />
      <Pine x={860} y={1385} s={1.1} />
      <Pine x={735} y={1398} s={0.85} />

      {/* birds gliding over the mountains */}
      <g className="rl-birds" stroke="#6d62a3" strokeWidth="2" strokeLinecap="round" fill="none" opacity=".55">
        <path d="M440 1215 q 7 -7 14 0 q 7 -7 14 0" />
        <path d="M475 1203 q 5 -5 10 0 q 5 -5 10 0" />
        <path d="M418 1201 q 5 -5 10 0 q 5 -5 10 0" />
      </g>

      {/* low mist sliding through the valley */}
      <ellipse
        className="rl-mist"
        cx="250"
        cy="1330"
        rx="170"
        ry="16"
        fill="#ffffff"
        opacity=".6"
        filter="url(#rl-soft)"
      />
      <ellipse
        className="rl-mist"
        style={{ animationDelay: '-9s' }}
        cx="780"
        cy="1350"
        rx="160"
        ry="14"
        fill="#ffffff"
        opacity=".55"
        filter="url(#rl-soft)"
      />

      {/* foothill under the final stop, so the valley is not empty */}
      <path d="M380 1420 C 430 1360 470 1335 500 1335 C 530 1335 570 1360 620 1420 Z" fill="#c4bfdd" />

      {/* zone captions as small pills on the far edge */}
      {(
        [
          [26, 'THE GARDEN · BASICS', '#3f7d3c'],
          [452, 'THE LAKES · RESEARCH', '#2f7aa3'],
          [956, 'THE DESERT · TRAPS & TESTS', '#97732f'],
          [1150, 'THE MOUNTAINS · GRADUATE', '#5e5596'],
        ] as const
      ).map(([y, label, c]) => (
        <g key={label} transform={`translate(20 ${y})`}>
          <rect x="0" y="-15" width={label.length * 8.6 + 24} height="24" rx="12" fill="#ffffff" opacity=".85" />
          <text
            x="12"
            y="2"
            fill={c}
            fontFamily="Inter, system-ui, sans-serif"
            fontSize="11.5"
            fontWeight="700"
            letterSpacing="1.4"
          >
            {label}
          </text>
        </g>
      ))}
    </g>
  )
}
