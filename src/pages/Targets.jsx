import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';

export default function Targets() {
  const [platform, setPlatform] = useState('instagram');
  const [username, setUsername] = useState('');
  const [interval, setInterval] = useState(24);
  const [targets, setTargets] = useState([]);
  const [error, setError] = useState(null);

  const load = async () => {
    if (!window.api) {
      setError('Electron IPC not available. Use the Electron app, not a browser tab.');
      return;
    }
    setTargets(await window.api.getTargets());
  };

  useEffect(() => { load(); }, []);

  const add = async () => {
    if (!window.api) {
      setError('Electron IPC not available. Use the Electron app, not a browser tab.');
      return;
    }
    const name = username.trim().replace(/^@/, '');
    if (!name) return;

    await window.api.addTarget({ platform, username: name, interval });
    setUsername('');
    await load();
  };

  const remove = async (id) => {
    await window.api.deleteTarget(id);
    await load();
  };

  return (
    <div>
      {error && <p style={{ color: 'red' }}>{error}</p>}

      <div>
        <select value={platform} onChange={(e) => setPlatform(e.target.value)}>
          <option value="instagram">Instagram</option>
          <option value="tiktok">TikTok</option>
          <option value="threads">Threads</option>
          <option value="snapchat">Snapchat</option>
          <option value="facebook">Facebook</option>
          <option value="reddit" disabled>Reddit (not available)</option>
          <option value="x" disabled>X (not available)</option>
        </select>

        <input
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          placeholder="username"
        />

        <input
          type="number"
          value={interval}
          onChange={(e) => setInterval(Number(e.target.value))}
          min={1}
        />

        <button onClick={add}>Add Target</button>
      </div>

      <ul>
        {targets.map((t) => (
          <li key={t.id}>
            {t.platform}: <Link to={`/profile/${t.id}`} style={{ color: '#8fa4ff' }}>{t.username}</Link> — every {t.interval_hours}h
            <button onClick={() => remove(t.id)}>Remove</button>
          </li>
        ))}
      </ul>
    </div>
  );
}
