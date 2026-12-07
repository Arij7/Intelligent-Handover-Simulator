import { formatDbm, formatNumber, formatTime } from '../utils/format';

function Metric({ label, value, unit, highlight = false, hint }) {
  return (
    <div className={`metric ${highlight ? 'is-highlight' : ''}`}>
      <span className="metric-label">{label}</span>
      <span className="metric-value">
        {value}
        {unit && <small> {unit}</small>}
      </span>
      {hint && <span className="metric-hint">{hint}</span>}
    </div>
  );
}

export default function LiveMonitoring({ sim, params }) {
  const margin = sim.serving === 1 ? sim.rss2 - sim.rss1 : sim.rss1 - sim.rss2;

  return (
    <div className="metric-grid">
      <Metric label="UE Position" value={formatNumber(sim.position, 1)} unit="m" />
      <Metric label="Distance to BS1" value={formatNumber(sim.distance1, 1)} unit="m" />
      <Metric label="Distance to BS2" value={formatNumber(sim.distance2, 1)} unit="m" />
      <Metric label="RSS BS1" value={formatDbm(sim.rss1).replace(' dBm', '')} unit="dBm" highlight={sim.serving === 1} />
      <Metric label="RSS BS2" value={formatDbm(sim.rss2).replace(' dBm', '')} unit="dBm" highlight={sim.serving === 2} />
      <Metric label="Serving Cell" value={`BS${sim.serving}`} highlight />
      <Metric label="Handover Count" value={sim.handoverCount} />
      <Metric label="Elapsed Time" value={formatTime(sim.time)} />
      <Metric
        label="Neighbour margin"
        value={formatNumber(margin, 1)}
        unit="dB"
        hint={`handover if > ${params.hysteresis} dB`}
      />
    </div>
  );
}