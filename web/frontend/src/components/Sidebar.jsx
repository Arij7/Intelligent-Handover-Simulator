import { Activity, Gauge, GitCompare, Info, LayoutDashboard, Settings as SettingsIcon, X } from 'lucide-react';

const NAV_ITEMS = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'live', label: 'Live Simulation', icon: Activity },
  { id: 'analysis', label: 'Handover Analysis', icon: GitCompare },
  { id: 'performance', label: 'Performance', icon: Gauge },
  { id: 'settings', label: 'Settings', icon: SettingsIcon },
];

export default function Sidebar({ activePage, onNavigate, open, onClose }) {
  return (
    <>
      <div className={`sidebar-overlay ${open ? 'show' : ''}`} onClick={onClose} />
      <aside className={`sidebar ${open ? 'open' : ''}`}>
        <div className="brand">
          <div className="brand-logo">IH</div>
          <div className="brand-text">
            <strong>Handover Simulator</strong>
            <span>Wireless network tool</span>
          </div>
          <button type="button" className="icon-btn sidebar-close" onClick={onClose} aria-label="Close menu">
            <X size={18} />
          </button>
        </div>

        <nav className="nav" aria-label="Main navigation">
          {NAV_ITEMS.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              type="button"
              className={`nav-item ${activePage === id ? 'active' : ''}`}
              aria-current={activePage === id ? 'page' : undefined}
              onClick={() => onNavigate(id)}
            >
              <Icon size={18} />
              <span>{label}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <button
            type="button"
            className={`nav-item ${activePage === 'about' ? 'active' : ''}`}
            aria-current={activePage === 'about' ? 'page' : undefined}
            onClick={() => onNavigate('about')}
          >
            <Info size={18} />
            <span>About Project</span>
          </button>
          <div className="sidebar-version">Version 1.0</div>
        </div>
      </aside>
    </>
  );
}
