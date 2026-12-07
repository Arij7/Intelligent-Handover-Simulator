import { useId } from 'react';
import { COLORS } from '../config/simulationConfig';
import { formatDbm, formatNumber } from '../utils/format';

const W = 900;
const H = 340;
const PAD = 100;
const BS_Y = 150;
const ROAD_Y = 290;
const COVERAGE_RADIUS = 400;

function BaseStation({ x, name, position, color, active, rss }) {
  return (
    <g transform={`translate(${x} ${BS_Y})`}>
      {active && <circle r="42" fill={color} className="topo-bs-pulse" />}
      <path d="M0 -24 L16 40 H-16 Z" fill="#0F1A2E" stroke={color} strokeWidth="2.5" strokeLinejoin="round" />
      <path d="M-11 18 H11 M-6 -2 H6" stroke={color} strokeWidth="2" strokeLinecap="round" />
      <circle cy="-30" r="5" fill={color} />
      <path d="M-13 -44 A18 18 0 0 1 13 -44" fill="none" stroke={color} strokeWidth="2.5" strokeLinecap="round" opacity={active ? 1 : 0.45} />
      <path d="M-22 -54 A28 28 0 0 1 22 -54" fill="none" stroke={color} strokeWidth="2.5" strokeLinecap="round" opacity={active ? 0.8 : 0.25} />

      {active && (
        <g transform="translate(0 -88)">
          <rect x="-38" y="-11" width="76" height="22" rx="11" fill={color} />
          <text textAnchor="middle" y="4" className="topo-badge-text">SERVING</text>
        </g>
      )}

      <rect x="-54" y="50" width="108" height="58" rx="10" className="topo-label-bg" />
      <text textAnchor="middle" y="69" className="topo-bs-name" fill={color}>{name}</text>
      <text textAnchor="middle" y="85" className="topo-muted">{position} m</text>
      <text textAnchor="middle" y="101" className="topo-mono">{rss}</text>
    </g>
  );
}

export default function NetworkTopology({ sim, params }) {
  const uid = useId().replace(/:/g, '');
  const span = params.bs2Position - params.bs1Position;
  const toX = (position) => PAD + ((position - params.bs1Position) / span) * (W - 2 * PAD);

  const bs1X = toX(params.bs1Position);
  const bs2X = toX(params.bs2Position);
  const ueX = toX(sim.position);
  const startX = toX(params.startPosition);
  const endX = toX(params.endPosition);

  const serving = sim.serving;
  const servingColor = serving === 1 ? COLORS.bs1 : COLORS.bs2;
  const servingX = serving === 1 ? bs1X : bs2X;
  const neighbourX = serving === 1 ? bs2X : bs1X;
  const lastEvent = sim.events[sim.events.length - 1];

  const ticks = [0, 0.25, 0.5, 0.75, 1].map((f) => params.bs1Position + f * span);

  return (
    <div className="topo">
      <svg className="topo-svg" viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Network topology with two base stations and a mobile user">
        <defs>
          <radialGradient id={`${uid}-g1`}>
            <stop offset="0%" stopColor={COLORS.bs1} stopOpacity="0.38" />
            <stop offset="100%" stopColor={COLORS.bs1} stopOpacity="0" />
          </radialGradient>
          <radialGradient id={`${uid}-g2`}>
            <stop offset="0%" stopColor={COLORS.bs2} stopOpacity="0.38" />
            <stop offset="100%" stopColor={COLORS.bs2} stopOpacity="0" />
          </radialGradient>
          <clipPath id={`${uid}-clip`}>
            <rect width={W} height={H} rx="12" />
          </clipPath>
        </defs>

        {/* Coverage zones */}
        <g clipPath={`url(#${uid}-clip)`}>
          <circle cx={bs1X} cy={BS_Y} r={COVERAGE_RADIUS} fill={`url(#${uid}-g1)`} opacity={serving === 1 ? 1 : 0.5} className="topo-zone" />
          <circle cx={bs2X} cy={BS_Y} r={COVERAGE_RADIUS} fill={`url(#${uid}-g2)`} opacity={serving === 2 ? 1 : 0.5} className="topo-zone" />
          <circle cx={bs1X} cy={BS_Y} r={COVERAGE_RADIUS * 0.88} fill="none" stroke={COLORS.bs1} strokeOpacity="0.35" strokeDasharray="6 8" />
          <circle cx={bs2X} cy={BS_Y} r={COVERAGE_RADIUS * 0.88} fill="none" stroke={COLORS.bs2} strokeOpacity="0.35" strokeDasharray="6 8" />
        </g>

        {/* Trajectory */}
        <line x1={startX} y1={ROAD_Y} x2={endX} y2={ROAD_Y} className="topo-road" />
        <line x1={startX} y1={ROAD_Y} x2={ueX} y2={ROAD_Y} className="topo-progress" stroke={servingColor} />
        {ticks.map((t) => (
          <g key={t}>
            <line x1={toX(t)} y1={ROAD_Y + 8} x2={toX(t)} y2={ROAD_Y + 14} className="topo-tick" />
            <text x={toX(t)} y={ROAD_Y + 30} textAnchor="middle" className="topo-muted">{Math.round(t)} m</text>
          </g>
        ))}

        {/* Handover markers */}
        {sim.events.map((event) => (
          <rect
            key={event.id}
            x="-5"
            y="-5"
            width="10"
            height="10"
            transform={`translate(${toX(event.position)} ${ROAD_Y}) rotate(45)`}
            fill={COLORS.amber}
          />
        ))}
        {lastEvent && (
          <circle key={lastEvent.id} cx={toX(lastEvent.position)} cy={ROAD_Y} r="9" className="topo-flash" stroke={COLORS.amber} />
        )}

        {/* Links: neighbour (faint) and serving (animated) */}
        <line x1={ueX} y1={ROAD_Y} x2={neighbourX} y2={BS_Y + 40} className="topo-link-muted" stroke={COLORS.muted} />
        <line x1={ueX} y1={ROAD_Y} x2={servingX} y2={BS_Y + 40} className="topo-link-active" stroke={servingColor} />

        {/* Base stations */}
        <BaseStation x={bs1X} name="BS1" position={params.bs1Position} color={COLORS.bs1} active={serving === 1} rss={formatDbm(sim.rss1)} />
        <BaseStation x={bs2X} name="BS2" position={params.bs2Position} color={COLORS.bs2} active={serving === 2} rss={formatDbm(sim.rss2)} />

        {/* User equipment */}
        <g transform={`translate(${ueX} ${ROAD_Y})`}>
          <circle r="18" fill={servingColor} className="topo-ue-pulse" />
          <circle r="11" fill="#0B1120" stroke={servingColor} strokeWidth="3" />
          <rect x="-3.5" y="-6" width="7" height="12" rx="1.5" fill="#F1F5F9" />
          <g transform="translate(0 -32)">
            <rect x="-48" y="-13" width="96" height="24" rx="12" className="topo-label-bg" />
            <text textAnchor="middle" y="4" className="topo-ue-text">UE · {formatNumber(sim.position, 0)} m</text>
          </g>
        </g>
      </svg>

      <div className="topo-legend">
        <span><i className="legend-line active" style={{ '--c': servingColor }} /> Serving link</span>
        <span><i className="legend-line muted" /> Neighbour cell</span>
        <span><i className="legend-diamond" /> Handover point</span>
        <span><i className="legend-dot" style={{ '--c': COLORS.bs1 }} /> BS1 zone</span>
        <span><i className="legend-dot" style={{ '--c': COLORS.bs2 }} /> BS2 zone</span>
      </div>
    </div>
  );
}