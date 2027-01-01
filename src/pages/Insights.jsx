import React, { useState, useContext, useEffect } from 'react';
import { AuthContext } from '../context/AuthContext';
import '../styles/Insights.css';

export default function Insights() {
  const { userId, selectedTargetId } = useContext(AuthContext);
  const [insights, setInsights] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (selectedTargetId) {
      loadInsights();
    }
  }, [selectedTargetId]);

  const loadInsights = async () => {
    if (!selectedTargetId || !userId) {
      setError('Please select a target first');
      return;
    }

    setLoading(true);
    try {
      const result = await window.api.getInsights(parseInt(selectedTargetId));
      if (result.error) {
        setError(result.error);
      } else {
        setInsights(result);
        setError('');
      }
    } catch (err) {
      setError(`Error loading insights: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  if (!userId) {
    return <div className="content-wrapper">Please sign in to view insights</div>;
  }

  if (!selectedTargetId) {
    return <div className="content-wrapper">Please select a target first</div>;
  }

  return (
    <div className="content-wrapper insights-page">
      <h1>🧠 AI Insights</h1>

      <button
        onClick={loadInsights}
        disabled={loading}
        className="btn btn-primary"
      >
        {loading ? 'Loading...' : 'Generate Insights'}
      </button>

      {error && <div className="error-message">{error}</div>}

      {insights && (
        <div className="insights-grid">
          <div className="insight-card">
            <h3>Personality Type</h3>
            <p className="insight-value">{insights.mbti}</p>
          </div>

          <div className="insight-card">
            <h3>Persona</h3>
            <p className="insight-value">{insights.persona}</p>
          </div>

          <div className="insight-card">
            <h3>Lifestyle</h3>
            <p className="insight-value">{insights.lifestyle}</p>
          </div>

          <div className="insight-card">
            <h3>Location</h3>
            <p className="insight-value">{insights.location}</p>
          </div>

          <div className="insight-card">
            <h3>Top Interests</h3>
            <ul>
              {(insights.interests || []).slice(0, 5).map((interest, i) => (
                <li key={i}>{interest}</li>
              ))}
            </ul>
          </div>

          <div className="insight-card">
            <h3>Engagement Patterns</h3>
            <p>Posts: {insights.patterns?.posting_frequency || 0}</p>
            <p>Trend: {insights.patterns?.engagement_trend || 'N/A'}</p>
          </div>

          <div className="insight-card full-width">
            <h3>Top Engaged Accounts</h3>
            <ul>
              {(insights.engaged_accounts || []).slice(0, 5).map((account, i) => (
                <li key={i}>
                  {account.username} ({account.comment_count} comments)
                </li>
              ))}
            </ul>
          </div>

          <div className="insight-card full-width">
            <h3>Psychological Profile</h3>
            <p><strong>Archetype:</strong> {insights.psychological_profile?.archetype}</p>
            <p><strong>Style:</strong> {insights.psychological_profile?.communication_style}</p>
            <p><strong>Engagement:</strong> {insights.psychological_profile?.engagement_level}</p>
          </div>
        </div>
      )}
    </div>
  );
}
