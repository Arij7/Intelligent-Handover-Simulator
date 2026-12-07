import { useEffect } from 'react';
import { Repeat, X } from 'lucide-react';
import { formatNumber } from '../utils/format';

export default function HandoverToast({ notification, onDismiss }) {
  useEffect(() => {
    if (!notification) return undefined;
    const timer = setTimeout(onDismiss, 5000);
    return () => clearTimeout(timer);
  }, [notification, onDismiss]);

  if (!notification) return null;

  return (
    <div className="toast" role="status" key={notification.id}>
      <span className="toast-icon">
        <Repeat size={18} />
      </span>
      <div className="toast-body">
        <strong>Handover #{notification.index}</strong>
        <span>
          BS{notification.from} → BS{notification.to} at {formatNumber(notification.position, 0)} m
        </span>
        <span className="toast-meta">
          RSS1 {formatNumber(notification.rss1)} dBm · RSS2 {formatNumber(notification.rss2)} dBm
        </span>
      </div>
      <button type="button" className="icon-btn" onClick={onDismiss} aria-label="Dismiss notification">
        <X size={16} />
      </button>
    </div>
  );
}
