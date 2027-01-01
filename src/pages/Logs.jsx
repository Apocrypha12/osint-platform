import React, { useState, useEffect } from 'react';
import logger from '../utils/logger';
import '../styles/Logs.css';

export default function Logs() {
  const [logs, setLogs] = useState([]);
  const [filter, setFilter] = useState('all');
  const [searchText, setSearchText] = useState('');

  useEffect(() => {
    // Refresh logs
    refreshLogs();
    const interval = setInterval(refreshLogs, 1000);
    return () => clearInterval(interval);
  }, []);

  const refreshLogs = () => {
    setLogs([...logger.getLogs()]);
  };

  const filteredLogs = logs.filter(log => {
    if (filter !== 'all' && log.level !== filter) return false;
    if (searchText && !log.message.toLowerCase().includes(searchText.toLowerCase())) return false;
    return true;
  });

  return (
    <div className="logs-page">
      <h2>📋 Application Logs</h2>

      <div className="logs-controls">
        <div className="filter-group">
          <label>Filter by level:</label>
          <select value={filter} onChange={(e) => setFilter(e.target.value)}>
            <option value="all">All</option>
            <option value="error">Error</option>
            <option value="warn">Warning</option>
            <option value="info">Info</option>
            <option value="debug">Debug</option>
          </select>
        </div>

        <div className="search-group">
          <input
            type="text"
            placeholder="Search logs..."
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
          />
        </div>

        <button onClick={refreshLogs} className="btn btn-small">
          🔄 Refresh
        </button>

        <button onClick={() => logger.clearLogs()} className="btn btn-small btn-secondary">
          🗑️ Clear
        </button>
      </div>

      <div className="logs-list">
        <div className="logs-stats">
          <span>{filteredLogs.length} logs</span>
          <span>Errors: {logs.filter(l => l.level === 'error').length}</span>
          <span>Warnings: {logs.filter(l => l.level === 'warn').length}</span>
        </div>

        {filteredLogs.length === 0 ? (
          <p className="no-logs">No logs to display</p>
        ) : (
          <table className="logs-table">
            <thead>
              <tr>
                <th>Time</th>
                <th>Level</th>
                <th>Message</th>
                <th>Data</th>
              </tr>
            </thead>
            <tbody>
              {filteredLogs.map((log, i) => (
                <tr key={i} className={`log-${log.level}`}>
                  <td className="time">{new Date(log.timestamp).toLocaleTimeString()}</td>
                  <td className="level">
                    <span className={`badge badge-${log.level}`}>{log.level.toUpperCase()}</span>
                  </td>
                  <td className="message">{log.message}</td>
                  <td className="data">
                    {log.data ? JSON.stringify(log.data).substring(0, 50) : '-'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
