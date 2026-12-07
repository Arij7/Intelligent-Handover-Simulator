import { useEffect } from 'react';
import { Info, TriangleAlert, X } from 'lucide-react';

/** Explicit API / MATLAB error or information: { kind: 'error' | 'info', title, message, hint }. */
export default function NoticeToast({ notice, onDismiss }) {
  const autoDismiss = notice?.kind === 'info';

  useEffect(() => {
    if (!autoDismiss) return undefined; // errors stay until dismissed or replaced
    const timer = setTimeout(onDismiss, 8000);
    return () => clearTimeout(timer);
  }, [autoDismiss, notice, onDismiss]);

  if (!notice) return null;
  const Icon = notice.kind === 'error' ? TriangleAlert : Info;

  return (
    <div className={`notice notice-${notice.kind}`} role={notice.kind === 'error' ? 'alert' : 'status'}>
      <span className="notice-icon">
        <Icon size={18} />
      </span>
      <div className="notice-body">
        <strong>{notice.title}</strong>
        <span>{notice.message}</span>
        {notice.hint && <span className="notice-hint">{notice.hint}</span>}
      </div>
      <button type="button" className="icon-btn" onClick={onDismiss} aria-label="Dismiss message">
        <X size={16} />
      </button>
    </div>
  );
}
