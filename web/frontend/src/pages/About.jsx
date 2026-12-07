import { Cpu, FlaskConical, Layers } from 'lucide-react';
import { MATLAB_REFERENCE } from '../config/simulationConfig';
import { IS_MATLAB_MODE } from '../services/simulationService';
import Card from '../components/Card';

export default function About() {
  return (
    <div className="page">
      <div className="grid-3">
        <Card title="Project" icon={Layers}>
          <p className="prose">
            Intelligent Handover Simulator studies the handover mechanism between two base stations (BS1 and BS2) for a mobile user
            moving along a 1000 m trajectory, with several hysteresis thresholds. The reference simulator is developed in MATLAB; this
            web application visualises and controls the simulation.
          </p>
        </Card>
        <Card title="Current frontend mode" icon={Cpu}>
          {IS_MATLAB_MODE ? (
            <p className="prose">
              <strong>MATLAB mode.</strong> Start sends the parameters to the FastAPI backend, which runs the project&apos;s MATLAB functions
              (<code>matlab -batch</code>). The browser only replays the samples computed by MATLAB; no simulation is computed in JavaScript.
              If MATLAB or the API fails, an error is shown: there is no silent fallback to the demo model.
            </p>
          ) : (
            <p className="prose">
              <strong>JS demo mode.</strong> The simulation runs in your browser with a simplified JavaScript model (log-distance path loss,
              n = 3.5, 2 GHz, 43 dBm). It does <strong>not</strong> execute MATLAB. Set <code>VITE_USE_LOCAL_SIMULATION=false</code> in{' '}
              <code>.env.local</code> and restart Vite to use MATLAB through the API.
            </p>
          )}
        </Card>
        <Card title="Validated MATLAB results (static)" icon={FlaskConical}>
          <p className="prose">
            Reference values copied from the validated MATLAB simulator ({MATLAB_REFERENCE.label}). They are documentation only: the
            analysis pages show freshly computed results.
          </p>
          <ul className="plain-list">
            {MATLAB_REFERENCE.handover.map((r) => (
              <li key={r.hysteresis}>H = {r.hysteresis} dB: {r.handovers} handover at {r.position} m</li>
            ))}
            {MATLAB_REFERENCE.pingPong.map((r) => (
              <li key={`pp-${r.hysteresis}`}>Noise, H = {r.hysteresis} dB: {r.handovers} handover(s)</li>
            ))}
          </ul>
        </Card>
      </div>
      <Card title="Technologies">
        <p className="prose">React · Vite · JavaScript · custom CSS · Recharts · Lucide React · SVG animations.</p>
      </Card>
    </div>
  );
}
