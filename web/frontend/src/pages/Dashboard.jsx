import { Activity, MapPin, RadioTower, Repeat } from 'lucide-react';
import { SIM_STATUS } from '../config/simulationConfig';
import { formatDbm, formatNumber, formatTime } from '../utils/format';
import Card from '../components/Card';
import EventLog from '../components/EventLog';
import NetworkTopology from '../components/NetworkTopology';
import RSSChart from '../components/RSSChart';
import SimulationControls from '../components/SimulationControls';
import SimulationSummary from '../components/SimulationSummary';
import StatCard from '../components/StatCard';

export default function Dashboard({ simulation, onNavigate }) {
  const { sim, params, start, pause, resume, reset, updateParam } = simulation;
  const status = SIM_STATUS[sim.status];
  const servingRss = sim.serving === 1 ? sim.rss1 : sim.rss2;

  return (
    <div className="page">
      <div className="grid-stats">
        <StatCard icon={Activity} label="Simulation Status" value={status.label} hint={`${formatTime(sim.time)} elapsed`} tone={status.tone} />
        <StatCard
          icon={RadioTower}
          label="Current Serving Cell"
          value={`BS${sim.serving}`}
          hint={`RSS ${formatDbm(servingRss)}`}
          tone={sim.serving === 1 ? 'primary' : 'secondary'}
        />
        <StatCard icon={Repeat} label="Handover Count" value={sim.handoverCount} hint={`Hysteresis H = ${params.hysteresis} dB`} tone="warning" />
        <StatCard
          icon={MapPin}
          label="UE Position"
          value={formatNumber(sim.position, 0)}
          unit=" m"
          hint={`BS1 ${formatNumber(sim.distance1, 0)} m · BS2 ${formatNumber(sim.distance2, 0)} m`}
          tone="secondary"
        />
      </div>

      <div className="grid-main">
        <Card
          title="Network Topology"
          subtitle="UE moving from BS1 to BS2"
          actions={
            <button type="button" className="btn btn-ghost btn-sm" onClick={() => onNavigate('live')}>
              Open live view
            </button>
          }
        >
          <NetworkTopology sim={sim} params={params} />
        </Card>

        <div className="stack">
          <Card title="Simulation Controls">
            <SimulationControls
              compact
              sim={sim}
              params={params}
              onStart={start}
              onPause={pause}
              onResume={resume}
              onReset={reset}
              onParamChange={updateParam}
            />
          </Card>
          <Card title="Simulation Summary">
            <SimulationSummary sim={sim} params={params} />
          </Card>
        </div>
      </div>

      <div className="grid-main">
        <Card title="RSS vs UE Position" subtitle="Received signal strength from BS1 and BS2">
          <RSSChart samples={sim.samples} events={sim.events} params={params} rssRange={sim.rssRange} />
        </Card>
        <Card title="Latest Handover Events">
          <EventLog events={sim.events} />
        </Card>
      </div>
    </div>
  );
}
