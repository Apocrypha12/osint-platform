import React, { useState, useEffect } from 'react';
import metrics from '../utils/metrics';
import '../styles/Metrics.css';

export default function Metrics() {
  const [summary, setSummary] = useState(null);
  const [refreshInterval, setRefreshInterval] = useState(true);

  useEffect(() => {
    refreshMetrics();
    if (refreshInterval) {
      const interval = setInterval(refreshMetrics, 2000);
      return () => clearInterval(interval);
    }
  }, [refreshInterval]);

  const refreshMetrics = () => {
    setSummary(metrics.getSummary());
  };

  if (!summary) return <div>Loading metrics...</div>;

  return (
    <div className="metrics-page">
      <div className="metrics-header">
        <h2>📊 Performance Metrics</h2>
        <label className="toggle">
          <input
            type="checkbox"
            checked={refreshInterval}
            onChange={(e) => setRefreshInterval(e.target.checked)}
          />
          Auto-refresh
        </label>
      </div>

      <div className="metrics-grid">
        <div className="metric-card">
          <h3>Uptime</h3>
          <p className="value">{(summary.uptime / 1000).toFixed(1)}s</p>
        </div>

        <div className="metric-card">
          <h3>API Calls</h3>
          <p className="value">{summary.totalApiCalls}</p>
          <p className="detail">Avg: {summary.avgApiTime}ms</p>
        </div>

        <div className="metric-card">
          <h3>Renders</h3>
          <p className="value">{summary.totalRenders}</p>
          <p className="detail">Avg: {summary.avgRenderTime}ms</p>
        </div>

        <div className="metric-card">
          <h3>FPS</h3>
          <p className="value">{summary.lastFps?.fps || 0}</p>
          <p className="detail">{summary.lastFps?.renders} renders</p>
        </div>

        {summary.currentMemory && (
          <div className="metric-card">
            <h3>Memory</h3>
            <p className="value">
              {(summary.currentMemory.usedJSHeapSize / 1024 / 1024).toFixed(1)}MB
            </p>
            <p className="detail">
              of {(summary.currentMemory.jsHeapSizeLimit / 1024 / 1024).toFixed(0)}MB
            </p>
          </div>
        )}
      </div>

      <div className="metrics-export">
        <button
          onClick={() => {
            const data = metrics.export();
            const json = JSON.stringify(data, null, 2);
            const blob = new Blob([json], { type: 'application/json' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `metrics-${Date.now()}.json`;
            a.click();
          }}
          className="btn btn-primary"
        >
          📥 Export Metrics
        </button>

        <button onClick={() => metrics.reset()} className="btn btn-secondary">
          🔄 Reset
        </button>
      </div>
    </div>
  );
}
