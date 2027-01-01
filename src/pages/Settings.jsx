import React, { useEffect, useState } from 'react';
import { errorText } from './featureHooks';
import '../styles/Settings.css';

function Settings() {
  const [settings, setSettings] = useState(null);
  const [message, setMessage] = useState(null);

  useEffect(() => {
    window.api.getSettings().then(setSettings, (err) => setMessage(errorText(err)));
  }, []);

  const handleChange = (key, value) => {
    setMessage(null);
    setSettings((current) => ({ ...current, [key]: value }));
  };

  const perform = async (task, done) => {
    try {
      const saved = await task();
      if (saved) setSettings(saved);
      setMessage(done);
    } catch (err) {
      setMessage(errorText(err));
    }
  };

  const handleSave = () => perform(() => window.api.saveSettings(settings), 'Settings saved.');
  const handleReset = () => {
    if (window.confirm('Reset every setting, including the Telegram token?')) {
      perform(() => window.api.resetSettings(), 'Settings reset.');
    }
  };
  const handleTest = () => perform(() => window.api.testTelegram(), 'Test message sent.');

  if (!settings) return <p role="status">{message || 'Loading settings…'}</p>;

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
                handleChange('pollingInterval', e.target.value)
              }
            />
            <small>Used for targets you add from now on</small>
          </div>

          <div className="settings-group checkbox">
            <input
              type="checkbox"
              id="autoPolling"
              checked={settings.autoPolling}
              onChange={(e) => handleChange('autoPolling', e.target.checked)}
            />
            <label htmlFor="autoPolling">Check Targets Automatically</label>
            <small>Checks each target when it is due, while the app is open</small>
          </div>

          <div className="settings-group">
            <label>Max Concurrent Pollers</label>
            <input type="number" value={1} disabled />
            <small>Accounts are always checked one at a time, so platforms do not block you</small>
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
            <small>Keep the photos and videos of posts when getting posts</small>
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
            <small>Show a Windows notification for follow changes and new posts</small>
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
            <small>Send the same alerts to Telegram</small>
          </div>

          {settings.telegramBot && (
            <div className="settings-group">
              <label>Telegram Bot Token</label>
              <input
                type="password"
                placeholder={settings.hasBotToken ? 'Saved. Enter a new one to replace it' : 'Enter your bot token'}
                value={settings.botToken || ''}
                onChange={(e) =>
                  handleChange('botToken', e.target.value)
                }
              />
              <small>Get this from @BotFather on Telegram. It is stored encrypted on this computer</small>
              <label htmlFor="telegramChatId" style={{ marginTop: 16 }}>Telegram Chat ID</label>
              <input
                type="text"
                id="telegramChatId"
                placeholder="For example 123456789"
                value={settings.telegramChatId}
                onChange={(e) => handleChange('telegramChatId', e.target.value)}
              />
              <small>@userinfobot on Telegram tells you yours. Send your bot any message first, or it may not write to you</small>
              <button className="btn btn-secondary" style={{ marginTop: 16 }} onClick={handleTest}>Send test message</button>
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
          {message && <p role="status">{message}</p>}
          <button className="btn btn-primary" onClick={handleSave}>
            Save Settings
          </button>
          <button className="btn btn-secondary" onClick={handleReset}>
            Reset to Defaults
          </button>
        </div>
      </div>
    </div>
  );
}

export default Settings;
