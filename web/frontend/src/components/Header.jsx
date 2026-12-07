import { Menu } from 'lucide-react';
import { DATA_SOURCE, IS_MATLAB_MODE } from '../services/simulationService';
import StatusBadge from './StatusBadge';

export default function Header({ title, subtitle, status, onMenuClick }) {
  return (
    <header className="header">
      <div className="header-left">
        <button type="button" className="icon-btn menu-btn" onClick={onMenuClick} aria-label="Open menu">
          <Menu size={20} />
        </button>
        <div>
          <h1 className="page-title">{title}</h1>
          <p className="page-subtitle">{subtitle}</p>
        </div>
      </div>
      <div className="header-right">
        <span className={`badge badge-mode ${IS_MATLAB_MODE ? 'badge-matlab' : 'badge-js'}`} title={DATA_SOURCE.detail}>
          {DATA_SOURCE.label}
        </span>
        <StatusBadge status={status} />
      </div>
    </header>
  );
}
