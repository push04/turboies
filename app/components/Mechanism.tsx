// A continuously running mechanism: three meshing gears and a crank-slider. Pure SVG + CSS, no scripts.
const M = 5;
function gear(z: number) {
  const pr = (M * z) / 2, root = pr - M * 1.15, tip = pr + M * 0.95, p = (2 * Math.PI) / z;
  const pt = (r: number, a: number) => `${(r * Math.cos(a)).toFixed(2)} ${(r * Math.sin(a)).toFixed(2)}`;
  let d = '';
  for (let k = 0; k < z; k++) {
    const c = k * p;
    d += `${k ? 'L' : 'M'}${pt(root, c - p * 0.48)}L${pt(tip, c - p * 0.2)}L${pt(tip, c + p * 0.2)}L${pt(root, c + p * 0.48)}`;
  }
  return { d: d + 'Z', pr };
}
const holes = (r: number, n: number, hr: number) => Array.from({ length: n }, (_, i) => { const a = (i / n) * Math.PI * 2; return [r * Math.cos(a), r * Math.sin(a), hr] as const; });

const GEARS = [
  { z: 20, x: 110, y: 112, phase: 0, dur: 24, rev: false, holes: holes(30, 5, 7.5), hub: 8 },
  { z: 10, x: 185, y: 112, phase: 18, dur: 12, rev: true, holes: [], hub: 6 },
  { z: 14, x: 255, y: 112, phase: 0, dur: 16.8, rev: false, holes: holes(21, 4, 5), hub: 6 },
];
// crank-slider geometry
const CX = 84, CY = 290, R = 28, L = 104, T = 5, N = 90;
const frames = Array.from({ length: N + 1 }, (_, i) => {
  const th = (i / N) * Math.PI * 2, px = CX + R * Math.cos(th), py = CY + R * Math.sin(th), phi = Math.asin(-(R * Math.sin(th)) / L), sx = px + L * Math.cos(phi);
  return { pct: ((i / N) * 100).toFixed(2), rod: `translate(${px.toFixed(2)}px,${py.toFixed(2)}px) rotate(${((phi * 180) / Math.PI).toFixed(3)}deg)`, sl: `translate(${sx.toFixed(2)}px,${CY}px)` };
});
const css =
  `@keyframes mg-rod{${frames.map((f) => `${f.pct}%{transform:${f.rod}}`).join('')}}` +
  `@keyframes mg-sl{${frames.map((f) => `${f.pct}%{transform:${f.sl}}`).join('')}}` +
  `@keyframes mg-turn{to{transform:rotate(360deg)}}@keyframes mg-flow{to{stroke-dashoffset:-24}}` +
  `.mg *{transform-box:view-box}.mg .spin{animation:mg-turn linear infinite}.mg .rev{animation-direction:reverse}` +
  `.mg .rod{animation:mg-rod ${T}s linear infinite}.mg .sl{animation:mg-sl ${T}s linear infinite}.mg .crank{transform-origin:${CX}px ${CY}px;animation:mg-turn ${T}s linear infinite}` +
  `.mg .flow{stroke-dasharray:4 8;animation:mg-flow 1.2s linear infinite}` +
  `@media(prefers-reduced-motion:reduce){.mg .spin,.mg .rod,.mg .sl,.mg .crank,.mg .flow{animation:none}}`;

export default function Mechanism() {
  return (
    <svg className="mg lp-art" viewBox="0 0 340 340" role="img" aria-label="A running mechanism: three meshing gears and a crank driving a piston">
      <style>{css}</style>
      <g fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinejoin="round" strokeLinecap="round">
        {GEARS.map((g, i) => {
          const { d } = gear(g.z);
          return (
            <g key={i} transform={`translate(${g.x} ${g.y})`}>
              <g transform={`rotate(${g.phase})`}>
                <g className={`spin${g.rev ? ' rev' : ''}`} style={{ transformOrigin: `${g.x}px ${g.y}px`, animationDuration: `${g.dur}s` }} transform={`translate(0 0)`}>
                  <g style={{}}>
                    <path d={d} />
                    <circle r={g.hub} />
                    {g.holes.map(([x, y, r], k) => <circle key={k} cx={x} cy={y} r={r} />)}
                    <path d={`M${-g.hub} 0H${g.hub}M0 ${-g.hub}V${g.hub}`} strokeWidth="1" />
                  </g>
                </g>
              </g>
            </g>
          );
        })}
        {/* centre lines */}
        <path className="flow" d="M110 112H255M110 112V168M185 112V168M255 112V168" strokeWidth="0.8" opacity=".5" />
        {/* crank-slider */}
        <path d={`M${CX - 44} ${CY + 52}H300M${CX - 44} ${CY + 52}v8M300 ${CY + 52}v8M${CX + 108} ${CY + 52}v8`} strokeWidth="1" />
        <path d={`M${CX + 52} ${CY - 26}H306M${CX + 52} ${CY + 26}H306`} strokeWidth="1.2" />
        <circle cx={CX} cy={CY} r={R} strokeDasharray="2 5" strokeWidth="1" opacity=".6" />
        <circle cx={CX} cy={CY} r="5" />
        <g className="crank"><path d={`M${CX} ${CY}H${CX + R}`} strokeWidth="2.4" /><circle cx={CX + R} cy={CY} r="4.5" /></g>
        <g className="rod"><path d={`M0 0H${L}`} strokeWidth="2.4" /><circle r="3" /></g>
        <g className="sl"><rect x="-14" y="-17" width="40" height="34" /><circle r="3.5" /><path d="M-14 0H-6" strokeWidth="1" /></g>
      </g>
    </svg>
  );
}
