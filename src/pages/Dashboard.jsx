import React, { useState, useEffect } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, BarChart, Bar } from 'recharts';
import '../styles/Dashboard.css';

function Dashboard() {
  const [stats, setStats] = useState({
    totalTargets: 0,
    totalProfiles: 0,
    totalPosts: 0,
    totalFollowers: 0,
    lastPoll: new Date(),
  });

  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchStats();
    const interval = setInterval(fetchStats, 30000); // Refresh every 30s
    return () => clearInterval(interval);
  }, []);

  const fetchStats = async () => {
    try {
      const data = await window.api.getStats();
      setStats(data);
      setLoading(false);
    } catch (error) {
      console.error('Error fetching stats:', error);
    }
  };

  // Sample data for charts
  const chartData = [
    { name: 'Mon', followers: 1200, posts: 400, engagement: 240 },
    { name: 'Tue', followers: 1400, posts: 500, engagement: 221 },
    { name: 'Wed', followers: 1600, posts: 450, engagement: 229 },
    { name: 'Thu', followers: 1800, posts: 600, engagement: 200 },
    { name: 'Fri', followers: 2200, posts: 550, engagement: 229 },
    { name: 'Sat', followers: 2400, posts: 700, engagement: 240 },
    { name: 'Sun', followers: 2500, posts: 800, engagement: 261 },
  ];

  return (
    <div className="dashboard">
      <div className="header">
        <h2>Dashboard</h2>
        <p className="last-updated">Last updated: {new Date().toLocaleTimeString()}</p>
      </div>

      {/* Stats Cards */}
      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-icon">🎯</div>
          <div className="stat-content">
            <h3>Targets</h3>
            <p className="stat-value">{stats.totalTargets}</p>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon">👤</div>
          <div className="stat-content">
            <h3>Profiles</h3>
            <p className="stat-value">{stats.totalProfiles}</p>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon">📝</div>
          <div className="stat-content">
            <h3>Posts</h3>
            <p className="stat-value">{stats.totalPosts}</p>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon">👥</div>
          <div className="stat-content">
            <h3>Followers</h3>
            <p className="stat-value">{stats.totalFollowers.toLocaleString()}</p>
          </div>
        </div>
      </div>

      {/* Charts */}
      <div className="charts-section">
        <div className="chart-container">
          <h3>Follower Growth</h3>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="name" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="followers" stroke="#667eea" />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div className="chart-container">
          <h3>Activity Overview</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="name" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Bar dataKey="posts" fill="#764ba2" />
              <Bar dataKey="engagement" fill="#f093fb" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Recent Activity */}
      <div className="activity-section">
        <h3>Recent Activity</h3>
        <div className="activity-list">
          <div className="activity-item">
            <span className="activity-type">📈</span>
            <div className="activity-content">
              <p>New post from @username</p>
              <small>2 minutes ago</small>
            </div>
          </div>
          <div className="activity-item">
            <span className="activity-type">👥</span>
            <div className="activity-content">
              <p>150 new followers</p>
              <small>15 minutes ago</small>
            </div>
          </div>
          <div className="activity-item">
            <span className="activity-type">💬</span>
            <div className="activity-content">
              <p>1.2K new comments</p>
              <small>1 hour ago</small>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Dashboard;
