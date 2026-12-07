import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Gauge, MoveHorizontal, ShieldCheck, Signal } from 'lucide-react';
import { CHART_THEME, COLORS, STRATEGY_LABELS } from '../config/simulationConfig';
import { useAnalysis } from '../hooks/useAnalysis';
import { formatNumber } from '../utils/format';
import Card from '../components/Card';
import { sourceKind } from '../utils/source';
import SourceBadge from '../components/SourceBadge';
import StatCard from '../components/StatCard';

const reduction = (base, value) => (base > 0 ? ((base - value) / base) * 100 : null);
const formatPercent = (value) => (value === null ? '—' : `${value.toFixed(0)}%`);

export default function Performance({ simulation }) {
  const { analysis, loading, error, errorHint } = useAnalysis(simulation.params);

  if (error) {
    return (
      <div className="page">
        <div className="note note-warn">
          Could not compute performance indicators: {error}
          {errorHint && <> {errorHint}</>}
        </div>
      </div>
    );
  }
  if (!analysis) {
    return (
      <div className="page">
        <Card title="Performance">
          <div className="empty-state">
            <p>{loading ? 'Computing indicators… (MATLAB mode: matlab -batch can take several seconds)' : 'No data available.'}</p>
          </div>
        </Card>
      </div>
    );
  }

  const kind = sourceKind(analysis.source);
  const engineName = kind === 'matlab' ? 'MATLAB' : 'JS demo';
  const sigma = analysis.pingPongSigma;

  const byH = (h) => analysis.configs.find((c) => c.hysteresis === h);
  const baseNoisy = byH(0).noisy.handoverCount;
  const pingPongHint = (h) => `${baseNoisy} → ${byH(h).noisy.handoverCount} handovers (σ = ${sigma} dB)`;

  const rows = analysis.configs.map((config) => ({
    h: config.hysteresis,
    clean: config.clean.handoverCount,
    noisy: config.noisy.handoverCount,
    reversals: config.noisy.metrics.pingPongCount,
    reduction: reduction(baseNoisy, config.noisy.handoverCount),
    meanRss: config.clean.metrics.meanServingRss,
    minRss: config.clean.metrics.minServingRss,
    delay: config.clean.metrics.handoverDelay,
  }));

  const countChart = rows.map((r) => ({ name: `H = ${r.h} dB`, clean: r.clean, noisy: r.noisy }));
  const delayChart = rows.map((r) => ({ name: `H = ${r.h} dB`, delay: r.delay }));
  const delay5 = rows.find((r) => r.h === 5)?.delay ?? null;

  return (
    <div className="page">
      <div className="grid-stats">
        <StatCard icon={ShieldCheck} label="Ping-pong reduction, H = 3 dB" value={formatPercent(rows.find((r) => r.h === 3)?.reduction ?? null)} hint={pingPongHint(3)} tone="secondary" />
        <StatCard icon={ShieldCheck} label="Ping-pong reduction, H = 5 dB" value={formatPercent(rows.find((r) => r.h === 5)?.reduction ?? null)} hint={pingPongHint(5)} tone="primary" />
        <StatCard icon={Signal} label="Mean serving RSS, H = 3 dB" value={formatNumber(byH(3).clean.metrics.meanServingRss)} unit=" dBm" hint={`${engineName}, no noise`} tone="success" />
        <StatCard icon={MoveHorizontal} label="Handover delay, H = 5 dB" value={formatNumber(delay5, 0)} unit=" m" hint={`vs equal-RSS point (${engineName})`} tone="warning" />
      </div>

      <div className="grid-2">
        <Card title="Handovers under RSS fluctuation" subtitle={`No noise vs σ = ${sigma} dB (${engineName})`} actions={<SourceBadge kind={kind} />}>
          <div className="chart-box" style={{ height: 300 }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={countChart} margin={{ top: 16, right: 16, left: 0, bottom: 8 }}>
                <CartesianGrid stroke={CHART_THEME.grid} strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="name" tick={CHART_THEME.axisTick} stroke={CHART_THEME.axisLine} />
                <YAxis allowDecimals={false} tick={CHART_THEME.axisTick} stroke={CHART_THEME.axisLine} width={44} label={{ value: 'Handovers', angle: -90, position: 'insideLeft', fill: '#94A3B8', fontSize: 12 }} />
                <Tooltip {...CHART_THEME.tooltip} cursor={{ fill: 'rgba(148,163,184,0.08)' }} />
                <Legend verticalAlign="top" height={30} />
                <Bar dataKey="clean" name="No noise" fill={COLORS.bs2} radius={[6, 6, 0, 0]} isAnimationActive={false} />
                <Bar dataKey="noisy" name={`Noise σ = ${sigma} dB`} fill={COLORS.amber} radius={[6, 6, 0, 0]} isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card title="Handover delay" subtitle="Distance travelled beyond the equal-RSS point (m)" actions={<SourceBadge kind={kind} />}>
          <div className="chart-box" style={{ height: 300 }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={delayChart} margin={{ top: 16, right: 16, left: 0, bottom: 8 }}>
                <CartesianGrid stroke={CHART_THEME.grid} strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="name" tick={CHART_THEME.axisTick} stroke={CHART_THEME.axisLine} />
                <YAxis tick={CHART_THEME.axisTick} stroke={CHART_THEME.axisLine} width={44} label={{ value: 'Delay (m)', angle: -90, position: 'insideLeft', fill: '#94A3B8', fontSize: 12 }} />
                <Tooltip {...CHART_THEME.tooltip} cursor={{ fill: 'rgba(148,163,184,0.08)' }} formatter={(v) => [`${Number(v).toFixed(0)} m`, 'Delay']} />
                <Bar dataKey="delay" name={engineName} fill={kind === 'matlab' ? COLORS.matlab : COLORS.bs2} radius={[6, 6, 0, 0]} isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      <Card title="Strategy comparison" icon={Gauge} subtitle={`All figures are computed by ${kind === 'matlab' ? 'MATLAB (matlab -batch)' : 'the local JavaScript demo model (MATLAB not used)'}`} actions={<SourceBadge kind={kind} />}>
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>Strategy</th>
                <th>Handovers (no noise)</th>
                <th>Handovers (noise)</th>
                <th>Ping-pong reversals (noise)</th>
                <th>Ping-pong reduction</th>
                <th>Mean serving RSS</th>
                <th>Min serving RSS</th>
                <th>Delay</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.h}>
                  <td><strong>{STRATEGY_LABELS[r.h] ?? `Hysteresis ${r.h} dB`}</strong></td>
                  <td>{r.clean}</td>
                  <td>{r.noisy}</td>
                  <td>{r.reversals}</td>
                  <td>{r.h === 0 ? 'baseline' : formatPercent(r.reduction)}</td>
                  <td>{formatNumber(r.meanRss)} dBm</td>
                  <td>{formatNumber(r.minRss)} dBm</td>
                  <td>{r.delay === null ? '—' : `${formatNumber(r.delay, 0)} m`}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="note">
          RSS noise: Gaussian, σ = {sigma} dB, seed {analysis.noiseSeed ?? '—'}. Ping-pong reduction is measured on the handover
          count with noise, relative to the no-hysteresis baseline.
          {kind !== 'matlab' && ' Demo mode: the JavaScript random generator differs from MATLAB, so the noise results are not those of MATLAB.'}
        </p>
      </Card>
    </div>
  );
}
