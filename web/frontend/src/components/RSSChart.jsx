import { useMemo } from 'react';
import { CartesianGrid, Legend, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { CHART_MAX_POINTS, CHART_THEME, COLORS } from '../config/simulationConfig';
import { IS_MATLAB_MODE, rssBounds } from '../services/simulationService';

/**
 * `rssRange` ({ min, max }) is the range of the values received from MATLAB. Without it, demo mode
 * estimates the axis from its own model; MATLAB mode uses a neutral axis until data arrive.
 */
export default function RSSChart({ samples, events, params, rssRange = null, height = 300 }) {
  const data = useMemo(() => {
    const stride = Math.max(1, Math.ceil(samples.length / CHART_MAX_POINTS));
    return samples
      .filter((_, index) => index % stride === 0 || index === samples.length - 1)
      .map((s) => ({
        position: Number(s.position.toFixed(1)),
        rss1: Number(s.rss1.toFixed(2)),
        rss2: Number(s.rss2.toFixed(2)),
      }));
  }, [samples]);

  const range = rssRange ?? (IS_MATLAB_MODE ? null : rssBounds(params));
  const margin = rssRange ? 0 : 3 * params.rssFluctuation;
  const yDomain = range
    ? [Math.floor((range.min - margin) / 10) * 10, Math.ceil((range.max + margin) / 10) * 10]
    : [-110, 10];

  const step = (params.endPosition - params.startPosition) / 5;
  const xTicks = Array.from({ length: 6 }, (_, i) => Math.round(params.startPosition + i * step));

  return (
    <div className="chart-box" style={{ height }}>
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 16, right: 16, left: 0, bottom: 8 }}>
          <CartesianGrid stroke={CHART_THEME.grid} strokeDasharray="3 3" />
          <XAxis
            dataKey="position"
            type="number"
            domain={[params.startPosition, params.endPosition]}
            ticks={xTicks}
            tick={CHART_THEME.axisTick}
            stroke={CHART_THEME.axisLine}
            height={46}
            label={{ value: 'UE Position (m)', position: 'insideBottom', offset: -4, fill: '#94A3B8', fontSize: 12 }}
          />
          <YAxis
            domain={yDomain}
            tick={CHART_THEME.axisTick}
            stroke={CHART_THEME.axisLine}
            width={56}
            label={{ value: 'RSS (dBm)', angle: -90, position: 'insideLeft', fill: '#94A3B8', fontSize: 12 }}
          />
          <Tooltip
            {...CHART_THEME.tooltip}
            labelFormatter={(label) => `UE at ${label} m`}
            formatter={(value, name) => [`${Number(value).toFixed(1)} dBm`, name]}
          />
          <Legend verticalAlign="top" height={30} />
          {events.map((event) => (
            <ReferenceLine
              key={event.id}
              x={event.position}
              stroke={COLORS.amber}
              strokeDasharray="4 4"
              label={{ value: `HO ${event.index}`, position: 'insideTopRight', fill: COLORS.amber, fontSize: 11 }}
            />
          ))}
          <Line type="monotone" dataKey="rss1" name="RSS BS1" stroke={COLORS.bs1} strokeWidth={2.5} dot={false} isAnimationActive={false} />
          <Line type="monotone" dataKey="rss2" name="RSS BS2" stroke={COLORS.bs2} strokeWidth={2.5} dot={false} isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}