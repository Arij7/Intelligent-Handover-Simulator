import { IS_MATLAB_MODE, referencePathLoss } from '../services/simulationService';
import { formatNumber, formatTime } from '../utils/format';

export default function SimulationSummary({ sim, params }) {
  const rows = [
    ['Scenario', `BS1 ${params.bs1Position} m ↔ BS2 ${params.bs2Position} m`],
    ['Model', `Log-distance, n = ${params.pathLossExponent}`],
    ['Frequency', `${params.frequencyGHz} GHz`],
    ['PL(d0)', `${formatNumber(IS_MATLAB_MODE ? sim.run?.paramsUsed?.referencePathLoss : referencePathLoss(params), 2)} dB`],
    ['Transmit power', `${params.txPower} dBm`],
    ['UE speed', `${params.ueSpeed} m/s`],
    ['Hysteresis H', `${params.hysteresis} dB`],
    ['RSS fluctuation', `${params.rssFluctuation} dB`],
    ['Elapsed time', formatTime(sim.time)],
    ['Samples', sim.samples.length],
  ];

  return (
    <div>
      <dl className="summary-list">
        {rows.map(([label, value]) => (
          <div key={label} className="summary-row">
            <dt>{label}</dt>
            <dd>{value}</dd>
          </div>
        ))}
      </dl>
      <p className="note">
        {!IS_MATLAB_MODE
          ? 'Values come from a simplified local JavaScript demo model. MATLAB is not used in this mode.'
          : sim.run
            ? `Trace computed by MATLAB ${sim.run.engine?.matlabVersion ?? ''} in ${formatNumber((sim.run.engine?.elapsedMs ?? NaN) / 1000, 1)} s (matlab -batch), replayed in the browser at ${params.speedFactor}×.`
            : 'Press Start: the trace is computed by MATLAB through the FastAPI backend, then replayed here.'}
      </p>
    </div>
  );
}