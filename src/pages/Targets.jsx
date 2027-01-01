import React, { useState, useEffect } from 'react';
import '../styles/Targets.css';

function Targets() {
  const [targets, setTargets] = useState([]);
  const [showAddForm, setShowAddForm] = useState(false);
  const [newTarget, setNewTarget] = useState({
    platform: 'instagram',
    username: '',
    interval: 24,
  });

  useEffect(() => {
    fetchTargets();
  }, []);

  const fetchTargets = async () => {
    try {
      const data = await window.api.getTargets();
      setTargets(data);
    } catch (error) {
      console.error('Error fetching targets:', error);
    }
  };

  const handleAddTarget = async () => {
    if (!newTarget.username) {
      alert('Please enter a username');
      return;
    }

    try {
      console.log('Attempting to add target:', newTarget);

      if (typeof window.api === 'undefined') {
        console.error('❌ window.api is undefined - preload not loaded');
        alert('ERROR: Electron IPC not available. Make sure you are using the Electron app, not a browser tab.');
        return;
      }

      console.log('Calling window.api.addTarget...');
      const result = await window.api.addTarget(
        newTarget.platform,
        newTarget.username,
        newTarget.interval
      );

      console.log('✅ Target added successfully:', result);
      setNewTarget({ platform: 'instagram', username: '', interval: 24 });
      setShowAddForm(false);
      fetchTargets();
    } catch (error) {
      console.error('❌ Error adding target:', error);
      alert(`Failed to add target: ${error.message}`);
    }
  };

  const handleRemoveTarget = async (targetId) => {
    if (confirm('Are you sure you want to remove this target?')) {
      try {
        await window.api.removeTarget(targetId);
        fetchTargets();
      } catch (error) {
        console.error('Error removing target:', error);
      }
    }
  };

  const platforms = ['instagram', 'reddit', 'tiktok', 'threads', 'facebook', 'snapchat'];

  return (
    <div className="targets">
      <div className="header">
        <h2>Tracked Targets</h2>
        <button
          className="btn btn-primary"
          onClick={() => setShowAddForm(!showAddForm)}
        >
          {showAddForm ? '✕ Cancel' : '+ Add Target'}
        </button>
      </div>

      {/* Add Target Form */}
      {showAddForm && (
        <div className="form-container">
          <div className="form-group">
            <label>Platform</label>
            <select
              value={newTarget.platform}
              onChange={(e) =>
                setNewTarget({ ...newTarget, platform: e.target.value })
              }
            >
              {platforms.map((p) => (
                <option key={p} value={p}>
                  {p.charAt(0).toUpperCase() + p.slice(1)}
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label>Username</label>
            <input
              type="text"
              placeholder="@username"
              value={newTarget.username}
              onChange={(e) =>
                setNewTarget({ ...newTarget, username: e.target.value })
              }
            />
          </div>

          <div className="form-group">
            <label>Poll Interval (hours)</label>
            <input
              type="number"
              min="1"
              max="720"
              value={newTarget.interval}
              onChange={(e) =>
                setNewTarget({ ...newTarget, interval: parseInt(e.target.value) })
              }
            />
          </div>

          <button className="btn btn-success" onClick={handleAddTarget}>
            Add Target
          </button>
        </div>
      )}

      {/* Targets List */}
      <div className="targets-list">
        {targets.length === 0 ? (
          <div className="empty-state">
            <p>No targets yet. Add one to get started!</p>
          </div>
        ) : (
          targets.map((target) => (
            <div key={target.id} className="target-card">
              <div className="target-header">
                <h3>{target.username}</h3>
                <span className="platform-badge">{target.platform}</span>
              </div>
              <div className="target-info">
                <p><strong>Added:</strong> {new Date(target.added_at).toLocaleDateString()}</p>
                <p><strong>Interval:</strong> Every {target.interval} hours</p>
                <p><strong>Status:</strong> <span className="status-active">Active</span></p>
              </div>
              <div className="target-stats">
                <div className="stat">
                  <span className="label">Followers</span>
                  <span className="value">{target.follower_count || 0}</span>
                </div>
                <div className="stat">
                  <span className="label">Posts</span>
                  <span className="value">{target.post_count || 0}</span>
                </div>
                <div className="stat">
                  <span className="label">Last Poll</span>
                  <span className="value">{target.last_poll ? new Date(target.last_poll).toLocaleDateString() : 'Never'}</span>
                </div>
              </div>
              <div className="target-actions">
                <button className="btn btn-sm btn-info">View</button>
                <button
                  className="btn btn-sm btn-danger"
                  onClick={() => handleRemoveTarget(target.id)}
                >
                  Remove
                </button>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}

export default Targets;
