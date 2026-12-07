import Card from '../components/Card';
import EventLog from '../components/EventLog';
import LiveMonitoring from '../components/LiveMonitoring';
import NetworkTopology from '../components/NetworkTopology';
import RSSChart from '../components/RSSChart';
import SimulationControls from '../components/SimulationControls';
import StatusBadge from '../components/StatusBadge';

export default function LiveSimulation({ simulation }) {
  const { sim, params, start, pause, resume, reset, updateParam } = simulation;

  return (
    <div className="page">
      <Card
        title="Network Topology"
        subtitle="Coverage zones, UE trajectory and active connection"
        actions={<StatusBadge status={sim.status} />}
      >
        <NetworkTopology sim={sim} params={params} />
      </Card>

      <div className="grid-2">
        <Card title="Simulation Controls" subtitle="Start, pause and tune the model while it runs">
          <SimulationControls
            sim={sim}
            params={params}
            onStart={start}
            onPause={pause}
            onResume={resume}
            onReset={reset}
            onParamChange={updateParam}
          />
        </Card>
        <Card title="Live Monitoring" subtitle="Updated at every simulation step">
          <LiveMonitoring sim={sim} params={params} />
        </Card>
      </div>

      <div className="grid-main">
        <Card title="RSS vs UE Position" subtitle="Dashed markers indicate handovers">
          <RSSChart samples={sim.samples} events={sim.events} params={params} rssRange={sim.rssRange} height={320} />
        </Card>
        <Card title="Handover Events">
          <EventLog events={sim.events} limit={8} />
        </Card>
      </div>
    </div>
  );
}
