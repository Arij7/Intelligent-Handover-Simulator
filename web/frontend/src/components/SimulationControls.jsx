import { Pause, Play, RotateCcw } from 'lucide-react';
import { HYSTERESIS_OPTIONS, PARAM_FIELD_INDEX, PLAYBACK_SPEEDS } from '../config/simulationConfig';
import { IS_MATLAB_MODE } from '../services/simulationService';
import { Segmented, SliderField } from './FormControls';

const bounds = (key) => {
  const { min, max, step } = PARAM_FIELD_INDEX[key];
  return { min, max, step };
};

export default function SimulationControls({
  sim,
  params,
  onStart,
  onPause,
  onResume,
  onReset,
  onParamChange,
  compact = false,
}) {
  const isLoading = sim.status === 'loading'; // MATLAB mode: request in flight
  const isRunning = sim.status === 'running';
  const isPaused = sim.status === 'paused';
  const isIdle = sim.status === 'idle';

  const span = params.endPosition - params.startPosition;
  const progress = Math.min(100, Math.max(0, ((sim.position - params.startPosition) / span) * 100));

  return (
    <div className="controls">
      <div className="btn-row">
        <button type="button" className="btn btn-primary" onClick={onStart} disabled={isLoading || isRunning || isPaused}>
          <Play size={16} /> Start
        </button>
        <button type="button" className="btn" onClick={onPause} disabled={!isRunning}>
          <Pause size={16} /> Pause
        </button>
        <button type="button" className="btn" onClick={onResume} disabled={!isPaused}>
          <Play size={16} /> Resume
        </button>
        <button type="button" className="btn btn-ghost" onClick={onReset} disabled={isIdle}>
          <RotateCcw size={16} /> Reset
        </button>
      </div>

      {isLoading && (
        <p className="note note-busy" role="status">
          MATLAB is computing the trace (matlab -batch starts a new MATLAB session: this can take several seconds).
          Reset cancels the wait.
        </p>
      )}

      <div className="progress-block">
        <div className="progress-head">
          <span>Trajectory progress</span>
          <strong>{progress.toFixed(0)}%</strong>
        </div>
        <div className="progress">
          <div className="progress-bar" style={{ width: `${progress}%` }} />
        </div>
      </div>

      {!compact && (
        <div className="controls-params">
          <SliderField label="UE Speed" unit="m/s" value={params.ueSpeed} {...bounds('ueSpeed')} onChange={(v) => onParamChange('ueSpeed', v)} />
          <SliderField label="Transmit Power" unit="dBm" value={params.txPower} {...bounds('txPower')} onChange={(v) => onParamChange('txPower', v)} />
          <SliderField label="RSS Fluctuation" unit="dB" decimals={1} value={params.rssFluctuation} {...bounds('rssFluctuation')} onChange={(v) => onParamChange('rssFluctuation', v)} />

          <div className="field">
            <div className="field-head">
              <span className="field-label">Hysteresis Threshold</span>
            </div>
            <Segmented
              ariaLabel="Hysteresis threshold"
              options={HYSTERESIS_OPTIONS}
              value={params.hysteresis}
              renderLabel={(h) => `${h} dB`}
              onChange={(v) => onParamChange('hysteresis', v)}
            />
          </div>

          <div className="field">
            <div className="field-head">
              <span className="field-label">Simulation Speed</span>
            </div>
            <Segmented
              ariaLabel="Playback speed"
              options={PLAYBACK_SPEEDS}
              value={params.speedFactor}
              renderLabel={(s) => `${s}×`}
              onChange={(v) => onParamChange('speedFactor', v)}
            />
          </div>

          {IS_MATLAB_MODE && (
            <p className="note">
              MATLAB mode: the speed only paces the replay. Changing any other parameter discards the current trace;
              press Start to compute it again with MATLAB.
            </p>
          )}
        </div>
      )}
    </div>
  );
}