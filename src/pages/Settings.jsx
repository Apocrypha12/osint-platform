import React, { useState } from 'react';
import '../styles/Settings.css';

function Settings() {
  const [settings, setSettings] = useState({
    pollingInterval: 24,
    maxConcurrent: 1,
    mediaDownload: true,
    telegramBot: false,
    botToken: '',
    notifications: true,
  });

  const handleChange = (key, value) => {
    setSettings({ ...settings, [key]: value });
  };

  const handleSave = () => {
    // TODO: Save settings to database
    alert('Settings saved successfully!');
  };

  return (
    <div className="settings">
      <div className="header">
        <h2>Settings</h2>
      </div>

      <div className="settings-container">
        {/* General Settings */}
        <div className="settings-section">
          <h3>General Settings</h3>
          <div className="settings-group">
            <label>Default Polling Interval (hours)</label>
            <input
              type="number"
              min="1"
              max="720"
              value={settings.pollingInterval}
              onChange={(e) =>
                handleChange('pollingInterval', parseInt(e.target.value))
              }
            />
            <small>How often targets are polled by default</small>
          </div>

          <div className="settings-group">
            <label>Max Concurrent Pollers</label>
            <input
              type="number"
              min="1"
              max="10"
              value={settings.maxConcurrent}
              onChange={(e) =>
                handleChange('maxConcurrent', parseInt(e.target.value))
              }
            />
            <small>CloakBrowser free tier allows 1 concurrent session</small>
          </div>
        </div>

        {/* Media Settings */}
        <div className="settings-section">
          <h3>Media Settings</h3>
          <div className="settings-group checkbox">
            <input
              type="checkbox"
              id="mediaDownload"
              checked={settings.mediaDownload}
              onChange={(e) =>
                handleChange('mediaDownload', e.target.checked)
              }
            />
            <label htmlFor="mediaDownload">Download Media Files</label>
            <small>Automatically download posts, stories, and profile pictures</small>
          </div>
        </div>

        {/* Notifications */}
        <div className="settings-section">
          <h3>Notifications</h3>
          <div className="settings-group checkbox">
            <input
              type="checkbox"
              id="notifications"
              checked={settings.notifications}
              onChange={(e) =>
                handleChange('notifications', e.target.checked)
              }
            />
            <label htmlFor="notifications">Enable Notifications</label>
            <small>Get alerts for new follows, posts, and engagement</small>
          </div>

          <div className="settings-group checkbox">
            <input
              type="checkbox"
              id="telegramBot"
              checked={settings.telegramBot}
              onChange={(e) =>
                handleChange('telegramBot', e.target.checked)
              }
            />
            <label htmlFor="telegramBot">Enable Telegram Bot</label>
            <small>Get updates via Telegram</small>
          </div>

          {settings.telegramBot && (
            <div className="settings-group">
              <label>Telegram Bot Token</label>
              <input
                type="password"
                placeholder="Enter your bot token"
                value={settings.botToken}
                onChange={(e) =>
                  handleChange('botToken', e.target.value)
                }
              />
              <small>Get this from @BotFather on Telegram</small>
            </div>
          )}
        </div>

        {/* About */}
        <div className="settings-section">
          <h3>About</h3>
          <div className="about-info">
            <p><strong>OSINT Platform</strong></p>
            <p>Version: 0.1.0</p>
            <p>Multi-platform social media intelligence collection system</p>
            <p><a href="#">Documentation</a> • <a href="#">GitHub</a> • <a href="#">Report Issue</a></p>
          </div>
        </div>

        {/* Action Buttons */}
        <div className="settings-actions">
          <button className="btn btn-primary" onClick={handleSave}>
            Save Settings
          </button>
          <button className="btn btn-secondary">
            Reset to Defaults
          </button>
        </div>
      </div>
    </div>
  );
}

export default Settings;
