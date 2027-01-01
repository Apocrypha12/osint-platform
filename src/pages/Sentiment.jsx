import React, { useState, useContext, useEffect } from 'react';
import { AuthContext } from '../context/AuthContext';
import '../styles/Sentiment.css';

export default function Sentiment() {
  const { userId, selectedTargetId } = useContext(AuthContext);
  const [sentiment, setSentiment] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (selectedTargetId) {
      loadSentiment();
    }
  }, [selectedTargetId]);

  const loadSentiment = async () => {
    if (!selectedTargetId || !userId) {
      setError('Please select a target first');
      return;
    }

    setLoading(true);
    try {
      const result = await window.api.analyzeSentiment(parseInt(selectedTargetId));
      if (result.error) {
        setError(result.error);
      } else {
        setSentiment(result);
        setError('');
      }
    } catch (err) {
      setError(`Error analyzing sentiment: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  if (!userId) {
    return <div className="content-wrapper">Please sign in to view sentiment analysis</div>;
  }

  if (!selectedTargetId) {
    return <div className="content-wrapper">Please select a target first</div>;
  }

  const summary = sentiment?.summary;

  return (
    <div className="content-wrapper sentiment-page">
      <h1>😊 Sentiment Analysis</h1>

      <button
        onClick={loadSentiment}
        disabled={loading}
        className="btn btn-primary"
      >
        {loading ? 'Analyzing...' : 'Analyze Comments'}
      </button>

      {error && <div className="error-message">{error}</div>}

      {summary && (
        <div className="sentiment-container">
          <div className="summary-card">
            <h2>📊 Summary</h2>
            <div className="stat-grid">
              <div className="stat">
                <span className="label">Total Comments</span>
                <span className="value">{summary.total_comments}</span>
              </div>
              <div className="stat">
                <span className="label">😊 Positive</span>
                <span className="value positive">{summary.positive_count}</span>
                <span className="ratio">{(summary.positive_ratio * 100).toFixed(1)}%</span>
              </div>
              <div className="stat">
                <span className="label">😐 Neutral</span>
                <span className="value neutral">{summary.neutral_count}</span>
              </div>
              <div className="stat">
                <span className="label">😞 Negative</span>
                <span className="value negative">{summary.negative_count}</span>
              </div>
              <div className="stat">
                <span className="label">Avg Sentiment</span>
                <span className={`value ${summary.avg_sentiment_score > 0 ? 'positive' : 'negative'}`}>
                  {summary.avg_sentiment_score.toFixed(2)}
                </span>
              </div>
              <div className="stat">
                <span className="label">Top Commenter</span>
                <span className="value">{summary.top_commenter || 'N/A'}</span>
              </div>
            </div>
          </div>

          <div className="sentiment-chart">
            <h3>Distribution</h3>
            <div className="bar-chart">
              <div className="bar-item">
                <div className="bar positive" style={{width: `${(summary.positive_count / summary.total_comments * 100) || 0}%`}}>
                  Positive
                </div>
              </div>
              <div className="bar-item">
                <div className="bar neutral" style={{width: `${(summary.neutral_count / summary.total_comments * 100) || 0}%`}}>
                  Neutral
                </div>
              </div>
              <div className="bar-item">
                <div className="bar negative" style={{width: `${(summary.negative_count / summary.total_comments * 100) || 0}%`}}>
                  Negative
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
