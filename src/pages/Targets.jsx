import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import StrategyHealthPanel from '../components/StrategyHealthPanel';
import InstagramLogin from '../components/InstagramLogin';
import { parseAccount } from '../components/parseAccount';
import { platformName, WITH_POSTS } from '../components/platforms';
import InstagramAvatar, { formatCount } from '../components/InstagramAvatar';
import '../styles/Instagram.css';

const STATUSES = ['all', 'active', 'restricted', 'rate_limited', 'not_found', 'deleted'];

export default function Targets() {
  const [platform, setPlatform] = useState('instagram');
  const [username, setUsername] = useState('');
  const [interval, setInterval] = useState(24);
  const [targets, setTargets] = useState([]);
  const [error, setError] = useState(null);
  const [fetching, setFetching] = useState(false);
  const [fetchResult, setFetchResult] = useState(null);
  const [statusFilter, setStatusFilter] = useState('all');
  const [search, setSearch] = useState('');
  const [reprobing, setReprobing] = useState(null);
  const [instagramView, setInstagramView] = useState(false);
  const [loginNeeded, setLoginNeeded] = useState(false);
  const [checking, setChecking] = useState([]);
  const [added, setAdded] = useState(null);

  const load = async () => {
    if (!window.api) {
      setError('Electron IPC not available. Use the Electron app, not a browser tab.');
      return;
    }
    setTargets(await window.api.getTargets());
  };

  useEffect(() => {
    load();
    window.api?.getSettings().then((s) => setInterval(s.pollingInterval));
  }, []);

  useEffect(() => {
    if (!fetching && !checking.length) return undefined;
    const timer = window.setInterval(load, 5000);
    return () => window.clearInterval(timer);
  }, [fetching, checking.length]);

  const fetchRecentPosts = async () => {
    setFetching(true);
    setFetchResult(null);
    const result = await window.api.fetchRecentPosts();
    setFetching(false);
    setFetchResult(result.output || 'Stopped. The posts saved so far are kept.');
    await load();
  };

  const add = async (event) => {
    event.preventDefault();
    if (!window.api) {
      setError('Electron IPC not available. Use the Electron app, not a browser tab.');
      return;
    }
    if (!username.trim()) return;
    let account;
    try {
      account = parseAccount(username, platform);
    } catch (e) {
      setError(e.message);
      return;
    }
    setError(null);
    setAdded(null);
    setUsername('');
    setPlatform(account.platform);
    const { id } = await window.api.addTarget({ ...account, interval });
    setChecking((ids) => [...ids, id]);
    await load();
    const result = await window.api.checkTarget(id);
    setChecking((ids) => ids.filter((other) => other !== id));
    setAdded({ id, ok: result.ok, text: result.output || 'Stopped. What was saved so far is kept.' });
    await load();
  };

  const reprobe = async (id) => {
    if (!window.api?.bypass?.reprobe) {
      setError('Electron IPC not available.');
      return;
    }
    setReprobing(id);
    setInstagramView(true);
    try {
      const result = await window.api.bypass.reprobe(id);
      setLoginNeeded(Boolean(result.loginNeeded));
      setError(result.ok ? null : `Still restricted: ${result.message}`);
    } catch (e) {
      setError(e.message);
    } finally {
      setReprobing(null);
      await load();
    }
  };

  const remove = async (id) => {
    await window.api.deleteTarget(id);
    await load();
  };

  const statusOf = (t) => t.status || 'active';
  const query = search.trim().replace(/^@/, '').toLowerCase();
  const filtered = targets.filter(
    (t) =>
      (statusFilter === 'all' || statusOf(t) === statusFilter) &&
      `${t.username} ${t.display_name || ''}`.toLowerCase().includes(query),
  );
  const count = (s) => (s === 'all' ? targets.length : targets.filter((t) => statusOf(t) === s).length);

  return (
    <div className="ig">
      <h2 className="page-title">Targets</h2>
      {error && <p className="ig-error">{error}</p>}
      {instagramView && <InstagramLogin needed={loginNeeded} />}

      <form className="ig-add" onSubmit={add}>
        <select aria-label="Platform" value={platform} onChange={(e) => setPlatform(e.target.value)}>
          <option value="instagram">Instagram</option>
          <option value="tiktok">TikTok</option>
          <option value="threads">Threads</option>
          <option value="snapchat">Snapchat</option>
          <option value="facebook">Facebook</option>
          <option value="reddit" disabled>Reddit (not available)</option>
          <option value="x">X</option>
        </select>
        <input
          className="grow"
          aria-label="Username"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          placeholder="Username or profile link"
        />
        <span className="ig-muted">every</span>
        <input
          type="number"
          aria-label="Hours between checks"
          value={interval}
          onChange={(e) => setInterval(Number(e.target.value))}
          min={1}
        />
        <span className="ig-muted">hours</span>
        <button type="submit" className="ig-btn primary">Add</button>
      </form>

      {checking.length > 0 && (
        <p className="ig-note ig-muted" role="status">
          Checking the account and getting its newest posts, up to 50. This can take a few minutes; you can keep using
          the app.
        </p>
      )}
      {added && (
        <p className={`ig-note ${added.ok ? 'ig-muted' : 'ig-error'}`} role="status">
          {added.text}{' '}{added.ok && <Link to={`/profile/${added.id}`}>Open the profile</Link>}
        </p>
      )}
      {platform === 'x' && (
        <p className="ig-note ig-muted">
          X is read through FxTwitter, a free public service, which sees the usernames you look up. The newest posts are
          complete; older ones are only those with photos or videos.
        </p>
      )}

      <div className="ig-tabs">
        {STATUSES.map((s) => (
          <button key={s} className={statusFilter === s ? 'selected' : ''} onClick={() => setStatusFilter(s)}>
            {s.replace(/_/g, ' ')} {count(s)}
          </button>
        ))}
      </div>

      <div className="ig-toolbar">
        <input aria-label="Search targets" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search" />
        {fetching ? (
          <button className="ig-btn" onClick={() => window.api.stopScheduler()}>Stop</button>
        ) : (
          <button className="ig-btn primary" onClick={fetchRecentPosts} disabled={!targets.length}>
            Get posts for all targets
          </button>
        )}
      </div>

      {fetching && (
        <p className="ig-note ig-muted">
          Getting up to 50 of the newest posts per target, about 3 seconds each. You can keep using the app.
        </p>
      )}
      {fetchResult && <pre className="ig-note ig-muted" role="status">{fetchResult}</pre>}

      {filtered.length > 0 ? (
        <div className="ig-cards">
          {filtered.map((t) => (
            <Link key={t.id} to={`/profile/${t.id}`} className="ig-card">
              <InstagramAvatar
                targetId={t.id}
                username={t.username}
                version={t.snapshot_id}
                hasPhoto={Boolean(t.has_avatar)}
                size={88}
              />
              <div>
                <b>{t.username}</b>
                <div className="ig-muted">
                  {t.platform !== 'instagram' && `${platformName(t.platform)}${t.display_name ? ' · ' : ''}`}
                  {t.display_name}{t.is_private ? `${t.display_name ? ' · ' : ''}Private` : ''}
                </div>
              </div>
              <div className="ig-counts">
                <div><b>{formatCount(t.post_count)}</b><span>posts</span></div>
                <div title={t.follower_count?.toLocaleString()}><b>{formatCount(t.follower_count)}</b><span>followers</span></div>
                <div><b>{formatCount(t.following_count)}</b><span>following</span></div>
              </div>
              {checking.includes(t.id)
                ? <span className="ig-tag">Checking…</span>
                : <span className={`ig-tag ${statusOf(t)}`}>{statusOf(t).replace(/_/g, ' ')}</span>}
              <div className="ig-muted">
                {!WITH_POSTS.includes(t.platform) ? 'Profile only' : t.post_count > 0 ? `${formatCount(t.saved_posts || 0)} of ${formatCount(t.post_count)} posts saved` : `${t.saved_posts || 0} posts saved`}
                {t.bypass_strategy && (
                  <span title={`Last successful bypass: ${t.bypass_at}`}> · via {t.bypass_strategy}</span>
                )}
              </div>
              <div className="ig-actions">
                {statusOf(t) === 'restricted' && (
                  <button
                    className="ig-btn primary"
                    disabled={reprobing === t.id}
                    onClick={(e) => {
                      e.preventDefault();
                      reprobe(t.id);
                    }}
                  >
                    {reprobing === t.id ? 'Checking…' : 'Re-probe'}
                  </button>
                )}
                <button
                  className="ig-btn"
                  onClick={(e) => {
                    e.preventDefault();
                    remove(t.id);
                  }}
                >
                  Remove
                </button>
              </div>
            </Link>
          ))}
        </div>
      ) : (
        <p className="ig-muted" style={{ textAlign: 'center', padding: 32 }}>
          {targets.length ? 'No targets match.' : 'No targets yet. Add a username above.'}
        </p>
      )}

      <div style={{ margin: '32px 0 24px' }}>
        <StrategyHealthPanel />
      </div>
    </div>
  );
}
