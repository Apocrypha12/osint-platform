import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import '../styles/Dashboard.css';

const REFRESH_MS = 30000;
const formatDay = (ms) => new Date(ms).toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
const formatTime = (value) => new Date(value).toLocaleString();
const formatCount = (n) => (n == null ? '—' : n.toLocaleString());
const formatCard = (n) =>
  n >= 10000000
    ? n.toLocaleString(undefined, { notation: 'compact', maximumFractionDigits: 1 })
    : formatCount(n);

function formatChange(current, previous) {
  if (current == null || previous == null) return '—';
  const change = current - previous;
  return change > 0 ? `+${change.toLocaleString()}` : change.toLocaleString();
}

function groupByTarget(snapshots) {
  const accounts = new Map();
  for (const s of snapshots) {
    if (!accounts.has(s.target_id)) {
      accounts.set(s.target_id, { id: s.target_id, name: `${s.platform}: ${s.username}`, points: [] });
    }
    accounts.get(s.target_id).points.push({ time: Date.parse(s.captured_at), followers: s.follower_count });
  }
  return [...accounts.values()];
}

function Dashboard() {
  const [stats, setStats] = useState(null);
  const [accounts, setAccounts] = useState([]);
  const [activity, setActivity] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [updatedAt, setUpdatedAt] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    const load = async () => {
      try {
        const [newStats, snapshots, newActivity] = await Promise.all([
          window.api.getStats(),
          window.api.getFollowerHistory(),
          window.api.getActivity(),
        ]);
        setStats(newStats);
        setAccounts(groupByTarget(snapshots));
        setActivity(newActivity);
        setUpdatedAt(new Date());
        setError(null);
      } catch (err) {
        setError(err.message);
      }
    };
    load();
    const timer = setInterval(load, REFRESH_MS);
    return () => clearInterval(timer);
  }, []);

  const selected = accounts.find((a) => a.id === selectedId) || accounts[0];
  const points = selected ? selected.points.filter((p) => p.followers != null) : [];
  const cards = [
    ['🎯', 'Targets', stats?.totalTargets],
    ['👤', 'Profiles', stats?.totalProfiles],
    ['📝', 'Saved posts', stats?.totalPosts],
    ['👥', 'Followers', stats?.totalFollowers],
  ];

  return (
    <div className="dashboard">
      <div className="header">
        <h2>Dashboard</h2>
        {updatedAt && <p className="last-updated">Last updated: {updatedAt.toLocaleTimeString()}</p>}
      </div>

      {error && <p role="alert">Could not load the dashboard: {error}</p>}

      <div className="stats-grid">
        {cards.map(([icon, label, value]) => (
          <div className="stat-card" key={label}>
            <div className="stat-icon">{icon}</div>
            <div className="stat-content">
              <h3>{label}</h3>
              <p className="stat-value">{formatCard(value)}</p>
            </div>
          </div>
        ))}
      </div>

      <div className="charts-section">
        <div className="chart-container">
          <div className="chart-title">
            <h3>Follower history</h3>
            {accounts.length > 1 && (
              <select
                aria-label="Account"
                value={selected.id}
                onChange={(e) => setSelectedId(Number(e.target.value))}
              >
                {accounts.map((a) => (
                  <option key={a.id} value={a.id}>{a.name}</option>
                ))}
              </select>
            )}
          </div>
          {points.length === 0 ? (
            <p className="chart-note">No follower counts yet. Add a target and run the scheduler.</p>
          ) : (
            <>
              <ResponsiveContainer width="100%" height={260}>
                <LineChart data={points} margin={{ top: 8, right: 16, bottom: 0, left: 8 }}>
                  <CartesianGrid stroke="#2d2d44" vertical={false} />
                  <XAxis
                    dataKey="time"
                    type="number"
                    scale="time"
                    domain={['dataMin', 'dataMax']}
                    tickFormatter={formatDay}
                    minTickGap={40}
                    stroke="#b0b0b0"
                    tickLine={false}
                  />
                  <YAxis
                    domain={['auto', 'auto']}
                    allowDecimals={false}
                    tickFormatter={formatCount}
                    width={100}
                    stroke="#b0b0b0"
                    axisLine={false}
                    tickLine={false}
                  />
                  <Tooltip
                    labelFormatter={formatTime}
                    formatter={(value) => [formatCount(value), 'Followers']}
                    contentStyle={{ background: '#1a1a2e', border: '1px solid #2d2d44' }}
                    itemStyle={{ color: '#ffffff' }}
                  />
                  <Line
                    type="linear"
                    dataKey="followers"
                    stroke="#667eea"
                    strokeWidth={2}
                    dot={points.length <= 30 ? { r: 4, fill: '#667eea' } : false}
                    isAnimationActive={false}
                  />
                </LineChart>
              </ResponsiveContainer>
              <p className="chart-note">
                {selected.name}
                {points.length === 1 && '. One check so far; the line starts after the next one.'}
              </p>
            </>
          )}
        </div>

        <div className="chart-container">
          <div className="chart-title">
            <h3>Accounts</h3>
          </div>
          {accounts.length === 0 ? (
            <p className="chart-note">Nothing collected yet.</p>
          ) : (
            <table className="accounts-table">
              <thead>
                <tr>
                  <th>Account</th>
                  <th className="number">Followers</th>
                  <th className="number">Change</th>
                  <th>Last check</th>
                </tr>
              </thead>
              <tbody>
                {accounts.map((a) => {
                  const last = a.points[a.points.length - 1];
                  const previous = a.points[a.points.length - 2];
                  return (
                    <tr key={a.id}>
                      <td><Link to={`/profile/${a.id}`}>{a.name}</Link></td>
                      <td className="number">{formatCount(last.followers)}</td>
                      <td className="number">{formatChange(last.followers, previous?.followers)}</td>
                      <td>{formatTime(last.time)}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}
        </div>
      </div>

      <div className="activity-section">
        <h3>Recent activity</h3>
        {activity.length === 0 && <p className="chart-note">No checks have run yet.</p>}
        <div className="activity-list">
          {activity.map((run) => (
            <div className="activity-item" key={run.id}>
              <span className="activity-type">{run.status === 'ok' ? '✅' : '⚠️'}</span>
              <div className="activity-content">
                <p>
                  {run.status === 'ok' ? 'Checked' : 'Check failed:'} {run.platform}
                  {run.username && ` / ${run.username}`}
                </p>
                <small>{formatTime(run.started_at)}{run.error && ` · ${run.error}`}</small>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export default Dashboard;
