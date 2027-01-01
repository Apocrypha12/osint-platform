import React, { useState, useEffect } from 'react';
import { Outlet, Link, useLocation, useNavigate } from 'react-router-dom';
import CreditBadge from './components/CreditBadge';
import NavIcon from './components/NavIcon';
import { useUser } from './pages/featureHooks';
import './styles/App.css';

const NAV = [
  ['Monitor', [
    ['/', 'dashboard', 'Dashboard'],
    ['/targets', 'targets', 'Targets'],
    ['/follows', 'follows', 'Follows'],
    ['/downloads', 'downloads', 'Downloads'],
  ]],
  ['Investigate', [
    ['/lookups', 'lookups', 'Lookups'],
    ['/cases', 'cases', 'Cases'],
    ['/tools', 'tools', 'Free Tools'],
  ]],
  ['Analyze', [
    ['/insights', 'insights', 'AI Insights'],
    ['/sentiment', 'sentiment', 'Sentiment'],
  ]],
  ['Account', [
    ['/credits', 'credits', 'Credits'],
    ['/settings', 'settings', 'Settings'],
  ]],
];

const isActive = (path, to) => path === to || (to === '/targets' && path.startsWith('/profile/'));

function App() {
  const location = useLocation();
  const navigate = useNavigate();
  const [isSchedulerRunning, setIsSchedulerRunning] = useState(false);
  const [schedulerResult, setSchedulerResult] = useState(null);
  const [currentUser] = useUser();

  // Initialize and check API
  useEffect(() => {
    console.log('App initialized');
    console.log('window.api available:', typeof window.api);

    if (typeof window.api === 'undefined') {
      console.error('❌ CRITICAL: window.api is undefined!');
      console.log('This means the Electron preload script is not loaded.');
      console.log('Make sure you are in the Electron app window, not a browser tab.');
    } else {
      console.log('✅ window.api is available:', Object.keys(window.api));
    }
  }, []);

  // Automatic checks start without a click, so the button follows the real state
  useEffect(() => {
    if (!window.api) return undefined;
    window.api.isSchedulerRunning().then(setIsSchedulerRunning);
    return window.api.onSchedulerRunning(setIsSchedulerRunning);
  }, []);

  // Handle Stripe deep links
  useEffect(() => {
    if (!window.api?.onDeepLink) return;

    const off = window.api.onDeepLink(({ route, params }) => {
      if (route !== 'credits') return;

      if (params.success) {
        console.log('✅ Payment received');
        window.dispatchEvent(new CustomEvent('credits:updated'));
        setTimeout(() => {
          navigate('/credits');
        }, 500);
      } else if (params.canceled) {
        console.log('ℹ️ Checkout canceled');
        navigate('/credits');
      }
    });

    return off;
  }, [navigate]);

  const handleRunScheduler = async () => {
    try {
      setSchedulerResult(null);
      setSchedulerResult(await window.api.runScheduler());
    } catch (error) {
      setSchedulerResult({ ok: false, output: error.message });
    }
  };

  const handleStopScheduler = async () => {
    try {
      await window.api.stopScheduler();
    } catch (error) {
      console.error('Error stopping scheduler:', error);
    }
  };

  return (
    <div className="app">
      {/* Sidebar Navigation */}
      <nav className="sidebar">
        <div className="sidebar-header">
          <h1>OSINT Platform</h1>
          <p className="version">v0.1.0</p>
        </div>

        <div className="nav-menu">
          {NAV.map(([group, links]) => (
            <div className="nav-group" key={group}>
              <p>{group}</p>
              {links.map(([to, icon, label]) => (
                <Link key={to} to={to} title={label} className={isActive(location.pathname, to) ? 'active' : ''}>
                  <NavIcon name={icon} /> {label}
                </Link>
              ))}
            </div>
          ))}
        </div>

        <div className="sidebar-footer">
          {isSchedulerRunning ? (
            <button
              className="btn btn-danger"
              onClick={handleStopScheduler}
            >
              Stop scheduler
            </button>
          ) : (
            <button
              className="btn btn-primary"
              onClick={handleRunScheduler}
            >
              Run scheduler
            </button>
          )}
        </div>
      </nav>

      {/* Main Content */}
      <main className="main-content">
        {currentUser && <div className="top-bar">
          <CreditBadge userId={currentUser} />
        </div>}

        {schedulerResult && (
          <div className="panel scheduler-result" role="status">
            <div>
              <strong>{schedulerResult.ok ? 'Scheduler finished' : 'Scheduler failed'}</strong>
              <button className="ig-btn" onClick={() => setSchedulerResult(null)}>Dismiss</button>
            </div>
            <pre>{schedulerResult.output}</pre>
          </div>
        )}
        <Outlet />
      </main>
    </div>
  );
}

export default App;
