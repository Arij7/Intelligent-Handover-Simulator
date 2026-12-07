import { useCallback, useEffect, useState } from 'react';
import Header from './components/Header';
import HandoverToast from './components/HandoverToast';
import NoticeToast from './components/NoticeToast';
import Sidebar from './components/Sidebar';
import { useSimulation } from './hooks/useSimulation';
import About from './pages/About';
import Dashboard from './pages/Dashboard';
import HandoverAnalysisPage from './pages/HandoverAnalysisPage';
import LiveSimulation from './pages/LiveSimulation';
import Performance from './pages/Performance';
import Settings from './pages/Settings';

const PAGES = {
  dashboard: {
    title: 'Network Simulation Dashboard',
    subtitle: 'Monitor and analyze wireless network handover performance.',
    Component: Dashboard,
  },
  live: {
    title: 'Live Simulation',
    subtitle: 'Move the UE between BS1 and BS2 and tune the model in real time.',
    Component: LiveSimulation,
  },
  analysis: {
    title: 'Handover Analysis',
    subtitle: 'Compare no hysteresis, H = 3 dB and H = 5 dB.',
    Component: HandoverAnalysisPage,
  },
  performance: {
    title: 'Performance',
    subtitle: 'Handover count, ping-pong reduction and signal quality indicators.',
    Component: Performance,
  },
  settings: {
    title: 'Settings',
    subtitle: 'Physical, mobility and network parameters of the model.',
    Component: Settings,
  },
  about: {
    title: 'About Project',
    subtitle: 'Intelligent Handover Simulator - web frontend.',
    Component: About,
  },
};

const pageFromHash = () => {
  const id = window.location.hash.replace('#', '');
  return PAGES[id] ? id : 'dashboard';
};

export default function App() {
  const [activePage, setActivePage] = useState(pageFromHash);
  const [menuOpen, setMenuOpen] = useState(false);
  const simulation = useSimulation(); // lives at app level: keeps running while navigating

  const navigate = useCallback((id) => {
    setActivePage(id);
    setMenuOpen(false);
    window.location.hash = id;
    window.scrollTo({ top: 0 });
  }, []);

  useEffect(() => {
    const onHashChange = () => setActivePage(pageFromHash());
    window.addEventListener('hashchange', onHashChange);
    return () => window.removeEventListener('hashchange', onHashChange);
  }, []);

  const { title, subtitle, Component } = PAGES[activePage];

  return (
    <div className="app-shell">
      <Sidebar activePage={activePage} onNavigate={navigate} open={menuOpen} onClose={() => setMenuOpen(false)} />
      <div className="main">
        <Header title={title} subtitle={subtitle} status={simulation.sim.status} onMenuClick={() => setMenuOpen(true)} />
        <main className="page-container">
          <div className="page-fade" key={activePage}>
            <Component simulation={simulation} onNavigate={navigate} />
          </div>
        </main>
      </div>
      <HandoverToast notification={simulation.notification} onDismiss={simulation.dismissNotification} />
      <NoticeToast notice={simulation.notice} onDismiss={simulation.dismissNotice} />
    </div>
  );
}
