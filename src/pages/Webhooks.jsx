import React, { useState } from 'react';
import webhooks from '../utils/webhooks';
import '../styles/Webhooks.css';

export default function Webhooks() {
  const [url, setUrl] = useState('');
  const [events, setEvents] = useState([]);
  const [secret, setSecret] = useState('');
  const [webhookList, setWebhookList] = useState(webhooks.getWebhooks());
  const [stats, setStats] = useState(webhooks.getStatistics());

  const eventOptions = [
    'follow_change',
    'new_post',
    'new_comment',
    'account_deleted',
    'analysis_complete',
    'credits_low'
  ];

  const handleAddWebhook = () => {
    if (!url) {
      alert('Please enter a URL');
      return;
    }

    webhooks.registerWebhook(url, events, secret || null);
    setWebhookList(webhooks.getWebhooks());
    setStats(webhooks.getStatistics());
    setUrl('');
    setEvents([]);
    setSecret('');
  };

  const handleRemoveWebhook = (id) => {
    webhooks.unregisterWebhook(id);
    setWebhookList(webhooks.getWebhooks());
    setStats(webhooks.getStatistics());
  };

  const handleToggleEvent = (event) => {
    setEvents(events.includes(event)
      ? events.filter(e => e !== event)
      : [...events, event]
    );
  };

  return (
    <div className="webhooks-page">
      <h2>🪝 Webhooks</h2>

      <div className="webhooks-stats">
        <div className="stat">
          <span>Active:</span>
          <strong>{stats.activeWebhooks}/{stats.totalWebhooks}</strong>
        </div>
        <div className="stat">
          <span>Events:</span>
          <strong>{stats.totalEvents}</strong>
        </div>
      </div>

      <div className="webhook-form">
        <h3>Register New Webhook</h3>

        <div className="form-group">
          <label>Webhook URL</label>
          <input
            type="url"
            placeholder="https://example.com/webhook"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
          />
        </div>

        <div className="form-group">
          <label>Events (leave empty for all)</label>
          <div className="event-checkboxes">
            {eventOptions.map(event => (
              <label key={event} className="checkbox">
                <input
                  type="checkbox"
                  checked={events.includes(event)}
                  onChange={() => handleToggleEvent(event)}
                />
                {event}
              </label>
            ))}
          </div>
        </div>

        <div className="form-group">
          <label>Secret (optional)</label>
          <input
            type="password"
            placeholder="Secret key for HMAC signing"
            value={secret}
            onChange={(e) => setSecret(e.target.value)}
          />
        </div>

        <button onClick={handleAddWebhook} className="btn btn-primary">
          ➕ Add Webhook
        </button>
      </div>

      <div className="webhooks-list">
        <h3>Registered Webhooks</h3>
        {webhookList.length === 0 ? (
          <p>No webhooks registered</p>
        ) : (
          <table className="webhooks-table">
            <thead>
              <tr>
                <th>URL</th>
                <th>Events</th>
                <th>Status</th>
                <th>Success</th>
                <th>Failures</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {webhookList.map(hook => (
                <tr key={hook.id} className={hook.active ? 'active' : 'inactive'}>
                  <td className="url">{hook.url.substring(0, 40)}...</td>
                  <td className="events">
                    {hook.events.length === 0 ? 'All' : hook.events.length}
                  </td>
                  <td className="status">
                    <span className={`badge ${hook.active ? 'success' : 'error'}`}>
                      {hook.active ? 'Active' : 'Disabled'}
                    </span>
                  </td>
                  <td className="success">{hook.successCount}</td>
                  <td className="failures">{hook.failureCount}</td>
                  <td className="action">
                    <button
                      onClick={() => handleRemoveWebhook(hook.id)}
                      className="btn btn-small btn-secondary"
                    >
                      Delete
                    </button>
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
