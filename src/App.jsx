import React, { useState, useEffect, useContext } from 'react';
import { Outlet, Link, useLocation, useNavigate } from 'react-router-dom';
import { AuthContext } from './context/AuthContext';
import './styles/App.css';

function App() {
  const location = useLocation();
  const navigate = useNavigate();
  const { userId, logout, selectedTargetId, selectTarget } = useContext(AuthContext);
  const [isSchedulerRunning, setIsSchedulerRunning] = useState(false);
  const [schedulerResult, setSchedulerResult] = useState(null);
  const [targets, setTargets] = useState([]);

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

  // Load targets
  useEffect(() => {
    const loadTargets = async () => {
      try {
        const targets = await window.api.getTargets();
        setTargets(targets || []);
      } catch (err) {
        console.error('Error loading targets:', err);
      }
    };
    loadTargets();
  }, []);

  // Redirect to sign-in if not authenticated
  useEffect(() => {
    if (!userId && location.pathname !== '/signin' && location.pathname !== '/free-tools') {
      navigate('/signin');
    }
  }, [userId, location.pathname, navigate]);

  const handleRunScheduler = async () => {
    try {
      setIsSchedulerRunning(true);
      setSchedulerResult(null);
      setSchedulerResult(await window.api.runScheduler());
    } catch (error) {
      setSchedulerResult({ ok: false, output: error.message });
    } finally {
      setIsSchedulerRunning(false);
    }
  };

  const handleStopScheduler = async () => {
    try {
      await window.api.stopScheduler();
    } catch (error) {
      console.error('Error stopping scheduler:', error);
    }
  };

  if (!userId && location.pathname !== '/signin' && location.pathname !== '/free-tools') {
    return <Outlet />;
  }

  return (
    <div className="app">
      {/* Sidebar Navigation */}
      <nav className="sidebar">
        <div className="sidebar-header">
          <h1>OSINT Platform</h1>
          <p className="version">v0.1.3</p>
        </div>

        {userId && (
          <div className="user-section">
            <p>Logged in as: <strong>{userId}</strong></p>
            <select
              value={selectedTargetId || ''}
              onChange={(e) => selectTarget(e.target.value || null)}
              className="target-selector"
            >
              <option value="">Select a target...</option>
              {targets.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.username} ({t.platform})
                </option>
              ))}
            </select>
            <button onClick={logout} className="btn btn-small">Logout</button>
          </div>
        )}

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
          {userId && (
            <>
              <li>
                <Link
                  to="/insights"
                  className={location.pathname === '/insights' ? 'active' : ''}
                >
                  🧠 AI Insights
                </Link>
              </li>
              <li>
                <Link
                  to="/sentiment"
                  className={location.pathname === '/sentiment' ? 'active' : ''}
                >
                  😊 Sentiment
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
            </>
          )}
          <li>
            <Link
              to="/free-tools"
              className={location.pathname === '/free-tools' ? 'active' : ''}
            >
              🎁 Free Tools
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
          <li style={{ borderTop: '1px solid var(--border-color)', paddingTop: 10, marginTop: 10 }}>
            <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>MONITORING</span>
          </li>
          {userId && (
            <>
              <li>
                <Link
                  to="/logs"
                  className={location.pathname === '/logs' ? 'active' : ''}
                >
                  📋 Logs
                </Link>
              </li>
              <li>
                <Link
                  to="/metrics"
                  className={location.pathname === '/metrics' ? 'active' : ''}
                >
                  📊 Metrics
                </Link>
              </li>
              <li>
                <Link
                  to="/webhooks"
                  className={location.pathname === '/webhooks' ? 'active' : ''}
                >
                  🪝 Webhooks
                </Link>
              </li>
            </>
          )}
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
