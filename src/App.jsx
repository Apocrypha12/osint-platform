import React, { useState, useEffect } from 'react';
import { Outlet, Link, useLocation, useNavigate } from 'react-router-dom';
import CreditBadge from './components/CreditBadge';
import { useUser } from './pages/featureHooks';
import './styles/App.css';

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

        <ul className="nav-menu">
          <li>
            <Link
              to="/"
              className={location.pathname === '/' ? 'active' : ''}
            >
              📊 Dashboard
            </Link>
          </li>
          <li>
            <Link
              to="/targets"
              className={location.pathname === '/targets' ? 'active' : ''}
            >
              🎯 Targets
            </Link>
          </li>
          <li>
            <Link
              to="/cases"
              className={location.pathname === '/cases' ? 'active' : ''}
            >
              📁 Cases
            </Link>
          </li>
          <li>
            <Link
              to="/follows"
              className={location.pathname === '/follows' ? 'active' : ''}
            >
              👥 Follows
            </Link>
          </li>
          <li>
            <Link
              to="/downloads"
              className={location.pathname === '/downloads' ? 'active' : ''}
            >
              ⬇️ Downloads
            </Link>
          </li>
          <li>
            <Link
              to="/insights"
              className={location.pathname === '/insights' ? 'active' : ''}
            >
              ✨ AI Insights
            </Link>
          </li>
          <li>
            <Link
              to="/sentiment"
              className={location.pathname === '/sentiment' ? 'active' : ''}
            >
              💬 Sentiment
            </Link>
          </li>
          <li>
            <Link
              to="/credits"
              className={location.pathname === '/credits' ? 'active' : ''}
            >
              💳 Credits
            </Link>
          </li>
          <li>
            <Link
              to="/tools"
              className={location.pathname === '/tools' ? 'active' : ''}
            >
              🔧 Free Tools
            </Link>
          </li>
          <li>
            <Link
              to="/settings"
              className={location.pathname === '/settings' ? 'active' : ''}
            >
              ⚙️ Settings
            </Link>
          </li>
        </ul>

        <div className="sidebar-footer">
          {isSchedulerRunning ? (
            <button
              className="btn btn-danger"
              onClick={handleStopScheduler}
            >
              ⏹️ Stop Scheduler
            </button>
          ) : (
            <button
              className="btn btn-primary"
              onClick={handleRunScheduler}
            >
              ▶️ Run Scheduler
            </button>
          )}
        </div>
      </nav>

      {/* Main Content */}
      <main className="main-content">
        {currentUser && <div style={{ display: 'flex', justifyContent: 'flex-end', alignItems: 'center', padding: '12px 20px', borderBottom: '1px solid #e5e7eb', gap: '16px' }}>
          <CreditBadge userId={currentUser} />
        </div>}

        {schedulerResult && (
          <div style={{ marginBottom: 20 }}>
            <strong>{schedulerResult.ok ? 'Scheduler finished' : 'Scheduler failed'}</strong>{' '}
            <button onClick={() => setSchedulerResult(null)}>Dismiss</button>
            <pre style={{ whiteSpace: 'pre-wrap', maxHeight: 240, overflow: 'auto' }}>
              {schedulerResult.output}
            </pre>
          </div>
        )}
        <Outlet />
      </main>
    </div>
  );
}

export default App;
