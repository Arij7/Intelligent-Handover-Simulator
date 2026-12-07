import { SIM_STATUS } from '../config/simulationConfig';

export default function StatusBadge({ status }) {
  const info = SIM_STATUS[status] ?? SIM_STATUS.idle;
  return (
    <span className={`badge badge-${info.tone}`}>
      <span className="dot" />
      {info.label}
    </span>
  );
}
