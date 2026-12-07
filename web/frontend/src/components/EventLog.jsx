import { Repeat } from 'lucide-react';
import { formatNumber } from '../utils/format';

export default function EventLog({ events, limit = 6 }) {
  const items = events.slice(-limit).reverse();

  if (items.length === 0) {
    return (
      <div className="empty-state">
        <Repeat size={22} />
        <p>No handover yet. Start the simulation to see events.</p>
      </div>
    );
  }

  return (
    <ul className="event-list">
      {items.map((event) => (
        <li key={event.id} className="event-item">
          <span className="event-index">#{event.index}</span>
          <div className="event-main">
            <strong>
              BS{event.from} → BS{event.to}
            </strong>
            <span>
              at {formatNumber(event.position, 0)} m · t = {formatNumber(event.time, 1)} s · H = {event.hysteresis} dB
            </span>
          </div>
          <div className="event-meta">
            <span>RSS1 {formatNumber(event.rss1)} dBm</span>
            <span>RSS2 {formatNumber(event.rss2)} dBm</span>
          </div>
        </li>
      ))}
    </ul>
  );
}