import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Cpu, RefreshCw } from 'lucide-react';
import { CHART_THEME, COLORS, H_COLORS, MATLAB_REFERENCE, STRATEGY_LABELS } from '../config/simulationConfig';
import { formatMeters, formatNumber } from '../utils/format';
import Card from './Card';
import { sourceKind } from '../utils/source';
import SourceBadge from './SourceBadge';

const POSITIONS_SHOWN = 6;

function describePositions(positions) {
  if (!positions || positions.length === 0) return 'no handover';
  const shown = positions.slice(0, POSITIONS_SHOWN).map((p) => `${p.toFixed(0)} m`).join(', ');
  return positions.length > POSITIONS_SHOWN ? `${shown} … (+${positions.length - POSITIONS_SHOWN})` : shown;
}

/** One column of a strategy card: everything shown comes from the analysis result. */
function RunColumn({ title, run }) {
  const { metrics } = run;
  const plural = run.handoverCount === 1 ? '' : 's';
  return (
    <div className="compare-col">
      <span className="compare-title">{title}</span>
      <div className="compare-big">
        {run.handoverCount}
        <small> handover{plural}</small>
      </div>
      <div className="compare-pos">{describePositions(metrics.positions)}</div>
      <ul className="metric-lines">
        <li title="Handovers that return to the previous cell (ping-pong)">
          <span>Ping-pong</span>
          <strong>{metrics.pingPongCount}</strong>
        </li>
        <li title="First handover position minus the equal-RSS point">
          <span>Delay</span>
          <strong>{metrics.handoverDelay === null ? '—' : formatMeters(metrics.handoverDelay)}</strong>
        </li>
        <li title="Mean RSS of the serving cell">
          <span>Mean RSS</span>
          <strong>{formatNumber(metrics.meanServingRss)} dBm</strong>
        </li>
        <li title="Minimum RSS of the serving cell">
          <span>Min RSS</span>
          <strong>{formatNumber(metrics.minServingRss)} dBm</strong>
        </li>
      </ul>
    </div>
  );
}

/** Tick values every `step`, from min to max (regular graduations). */
const regularTicks = (min, max, step) => Array.from({ length: Math.floor((max - min) / step) + 1 }, (_, i) => min + i * step);

const axisLabel = (value, angle) => ({
  value,
  ...(angle ? { angle, position: 'insideLeft' } : { position: 'insideBottom', offset: -4 }),
  fill: '#94A3B8',
  fontSize: 12,
});

export default function HandoverAnalysis({ analysis, loading, error, errorHint, onRefresh }) {
  if (error) {
    return (
      <div className="note note-warn">
        Could not compute the analysis: {error}
        {errorHint && <> {errorHint}</>}
        {onRefresh && (
          <>
            {' '}
            <button type="button" className="btn btn-sm" onClick={onRefresh}>
              <RefreshCw size={14} /> Try again
            </button>
          </>
        )}
      </div>
    );
  }
  if (!analysis) {
    return (
      <Card title="Handover Analysis">
        <div className="empty-state">
          <p>{loading ? 'Computing comparison… (MATLAB mode: matlab -batch can take several seconds)' : 'No data available.'}</p>
        </div>
      </Card>
    );
  }

  const kind = sourceKind(analysis.source);
  const isMatlab = kind === 'matlab';
  const { configs } = analysis;
  const sigma = analysis.pingPongSigma;
  const noiseLabel = `Noise σ = ${sigma} dB`;
  const engine = analysis.engine ?? null;

  const positionData = configs.map((c) => ({
    name: `H = ${c.hysteresis} dB`,
    position: c.clean.metrics.firstHandoverPosition,
  }));
  const countData = configs.map((c) => ({
    name: `H = ${c.hysteresis} dB`,
    clean: c.clean.handoverCount,
    noisy: c.noisy.handoverCount,
  }));

  // Decision-margin window: around the handover positions received (no fixed geometry).
  const handoverPositions = configs.map((c) => c.clean.metrics.firstHandoverPosition).filter(Number.isFinite);
  const curve = analysis.diffCurve;
  const lo = handoverPositions.length ? Math.floor((Math.min(...handoverPositions) - 100) / 50) * 50 : curve[0]?.position ?? 0;
  const hi = handoverPositions.length ? Math.ceil((Math.max(...handoverPositions) + 100) / 50) * 50 : curve[curve.length - 1]?.position ?? 1;
  const diffData = curve.filter((p) => p.position >= lo && p.position <= hi);
  const diffs = diffData.map((p) => p.diff);
  const maxH = Math.max(...configs.map((c) => c.hysteresis));
  const diffDomain = [Math.floor(Math.min(...diffs, 0) / 5) * 5, Math.ceil(Math.max(...diffs, maxH + 1) / 5) * 5];
  const diffTicks = regularTicks(diffDomain[0], diffDomain[1], 5);
  const maxPosition = Math.max(...positionData.map((d) => d.position ?? 0), 0);
  const positionTop = Math.max(200, Math.ceil((maxPosition + 50) / 200) * 200);

  const engineRows = [
    ['Engine', isMatlab ? `MATLAB ${engine?.matlabVersion ?? ''}`.trim() : 'Local JavaScript model (MATLAB not used)'],
    ['Calculation time', engine?.elapsedMs != null ? `${formatNumber(engine.elapsedMs / 1000, 1)} s (includes the MATLAB start-up)` : '—'],
    ['RSS noise σ', `${sigma} dB`],
    ['Noise seed', analysis.noiseSeed ?? '—'],
    ['Spatial resolution', `${formatNumber(analysis.resolutionMeters, 2)} m / sample`],
    ['Cell edge (midpoint)', `${analysis.midpoint} m`],
  ];

  return (
    <>
      <div className="grid-3">
        {configs.map((config) => (
          <Card
            key={config.hysteresis}
            title={STRATEGY_LABELS[config.hysteresis] ?? `Hysteresis ${config.hysteresis} dB`}
            subtitle={`H = ${config.hysteresis} dB`}
            actions={<SourceBadge kind={kind} />}
          >
            <div className="compare-block">
              <RunColumn title="No noise" run={config.clean} />
              <RunColumn title={noiseLabel} run={config.noisy} />
            </div>
          </Card>
        ))}
      </div>

      <div className="grid-2">
        <Card title="Handover position" subtitle="First handover without noise, per hysteresis">
          <div className="chart-box" style={{ height: 300 }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={positionData} margin={{ top: 16, right: 16, left: 0, bottom: 8 }}>
                <CartesianGrid stroke={CHART_THEME.grid} strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="name" tick={CHART_THEME.axisTick} stroke={CHART_THEME.axisLine} />
                <YAxis
                  domain={[0, positionTop]}
                  ticks={regularTicks(0, positionTop, 200)}
                  tick={CHART_THEME.axisTick}
                  stroke={CHART_THEME.axisLine}
                  width={56}
                  label={axisLabel('Position (m)', -90)}
                />
                <Tooltip {...CHART_THEME.tooltip} cursor={{ fill: 'rgba(148,163,184,0.08)' }} formatter={(v) => [formatMeters(v), 'Handover position']} />
                <Bar dataKey="position" name={isMatlab ? 'MATLAB' : 'JS demo'} fill={isMatlab ? COLORS.matlab : COLORS.bs2} radius={[6, 6, 0, 0]} isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card title="Decision margin" subtitle="RSS(BS2) − RSS(BS1) against the hysteresis thresholds (no noise)">
          <div className="chart-box" style={{ height: 300 }}>
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={diffData} margin={{ top: 16, right: 24, left: 0, bottom: 8 }}>
                <CartesianGrid stroke={CHART_THEME.grid} strokeDasharray="3 3" />
                <XAxis
                  dataKey="position"
                  type="number"
                  domain={[lo, hi]}
                  allowDataOverflow
                  tick={CHART_THEME.axisTick}
                  stroke={CHART_THEME.axisLine}
                  height={46}
                  label={axisLabel('UE Position (m)')}
                />
                <YAxis domain={diffDomain} ticks={diffTicks} allowDataOverflow tick={CHART_THEME.axisTick} stroke={CHART_THEME.axisLine} width={56} label={axisLabel('ΔRSS (dB)', -90)} />
                <Tooltip {...CHART_THEME.tooltip} labelFormatter={(l) => `UE at ${l} m`} formatter={(v) => [`${Number(v).toFixed(2)} dB`, 'RSS2 − RSS1']} />
                {configs.map((c) => (
                  <ReferenceLine
                    key={`y-${c.hysteresis}`}
                    y={c.hysteresis}
                    stroke={H_COLORS[c.hysteresis]}
                    strokeDasharray="5 5"
                    label={{ value: `H = ${c.hysteresis} dB`, position: 'insideTopLeft', fill: H_COLORS[c.hysteresis], fontSize: 11 }}
                  />
                ))}
                {configs.map((c) =>
                  c.clean.metrics.firstHandoverPosition !== null ? (
                    <ReferenceLine key={`x-${c.hysteresis}`} x={c.clean.metrics.firstHandoverPosition} stroke={H_COLORS[c.hysteresis]} strokeOpacity={0.6} />
                  ) : null
                )}
                <Line type="monotone" dataKey="diff" name="RSS2 − RSS1" stroke={COLORS.amber} strokeWidth={2.5} dot={false} isAnimationActive={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      <div className="grid-2">
        <Card title="Handovers: no noise vs RSS fluctuation" subtitle={`${noiseLabel}, seed ${analysis.noiseSeed ?? '—'}`}>
          <div className="chart-box" style={{ height: 300 }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={countData} margin={{ top: 16, right: 16, left: 0, bottom: 8 }}>
                <CartesianGrid stroke={CHART_THEME.grid} strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="name" tick={CHART_THEME.axisTick} stroke={CHART_THEME.axisLine} />
                <YAxis allowDecimals={false} tick={CHART_THEME.axisTick} stroke={CHART_THEME.axisLine} width={44} label={axisLabel('Handovers', -90)} />
                <Tooltip {...CHART_THEME.tooltip} cursor={{ fill: 'rgba(148,163,184,0.08)' }} />
                <Legend verticalAlign="top" height={30} />
                <Bar dataKey="clean" name="No noise" fill={COLORS.bs2} radius={[6, 6, 0, 0]} isAnimationActive={false} />
                <Bar dataKey="noisy" name={noiseLabel} fill={COLORS.amber} radius={[6, 6, 0, 0]} isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card
          title="Calculation engine"
          icon={Cpu}
          actions={
            <>
              <SourceBadge kind={kind} />
              {onRefresh && (
                <button type="button" className="btn btn-sm" onClick={onRefresh} disabled={loading}>
                  <RefreshCw size={14} /> {loading ? 'Computing…' : 'Recompute'}
                </button>
              )}
            </>
          }
        >
          <dl className="summary-list">
            {engineRows.map(([label, value]) => (
              <div key={label} className="summary-row">
                <dt>{label}</dt>
                <dd>{value}</dd>
              </div>
            ))}
          </dl>
          <p className="note">
            {isMatlab
              ? `Computed by MATLAB (matlab -batch) with the project functions. Positions are limited by the sampling resolution of ${formatNumber(analysis.resolutionMeters, 2)} m.`
              : 'Demo mode: computed by the local JavaScript model; MATLAB is not used. Its random generator differs from MATLAB, so the noise results cannot be expected to match.'}
          </p>
        </Card>
      </div>

      {!isMatlab && (
        <Card title="MATLAB reference values" subtitle="Static values copied from validated MATLAB runs, for context only">
          <ul className="plain-list">
            {MATLAB_REFERENCE.handover.map((r) => (
              <li key={`h-${r.hysteresis}`}>H = {r.hysteresis} dB: {r.handovers} handover at {r.position} m</li>
            ))}
            {MATLAB_REFERENCE.pingPong.map((r) => (
              <li key={`p-${r.hysteresis}`}>Noise, H = {r.hysteresis} dB: {r.handovers} handover(s)</li>
            ))}
          </ul>
          <p className="note">These values are not computed by this demo. Switch to MATLAB mode to compute them.</p>
        </Card>
      )}
    </>
  );
}
