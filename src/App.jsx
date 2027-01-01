import React, { useState, useEffect } from 'react';
import { Outlet, Link, useLocation } from 'react-router-dom';
import './styles/App.css';

function App() {
  const location = useLocation();
  const [isSchedulerRunning, setIsSchedulerRunning] = useState(false);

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

  const handleRunScheduler = async () => {
    try {
      setIsSchedulerRunning(true);
      const result = await window.api.runScheduler();
      console.log('Scheduler result:', result);
      setTimeout(() => setIsSchedulerRunning(false), 3000);
    } catch (error) {
      console.error('Error running scheduler:', error);
      setIsSchedulerRunning(false);
    }
  };

  const handleStopScheduler = async () => {
    try {
      const result = await window.api.stopScheduler();
      console.log('Stop result:', result);
      setIsSchedulerRunning(false);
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
        <Outlet />
      </main>
    </div>
  );
}

export default App;
