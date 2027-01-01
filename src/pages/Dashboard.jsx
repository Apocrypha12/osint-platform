import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import InstagramAvatar from '../components/InstagramAvatar';
import '../styles/Instagram.css';
import '../styles/Dashboard.css';

const REFRESH_MS = 30000;
const DAY_MS = 86400000;
const formatDay = (ms) => new Date(ms).toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
const formatClock = (ms) => new Date(ms).toLocaleTimeString(undefined, { hour: 'numeric', minute: '2-digit' });
const formatTime = (value) => new Date(value).toLocaleString();
const formatCount = (n) => (n == null ? '—' : n.toLocaleString());

function formatAgo(value) {
  const minutes = Math.round((Date.now() - new Date(value)) / 60000);
  if (minutes < 1) return 'just now';
  if (minutes < 60) return `${minutes} min ago`;
  if (minutes < 1440) return `${Math.round(minutes / 60)} h ago`;
  return formatDay(value);
}

function groupByTarget(snapshots) {
  const history = new Map();
  for (const s of snapshots) {
    if (s.follower_count == null) continue;
    if (!history.has(s.target_id)) history.set(s.target_id, []);
    history.get(s.target_id).push({ time: Date.parse(s.captured_at), followers: s.follower_count });
  }
  return history;
}

function toAccount(target, points = []) {
  const last = points[points.length - 1];
  const since = (n) => (points.length > 1 ? last.followers - points[n < 0 ? points.length + n : n].followers : null);
  return { ...target, points, last, change: since(-2), total: since(0) };
}

function Change({ value }) {
  if (value == null) return <span className="muted">—</span>;
  if (value === 0) return <span className="muted">0</span>;
  return (
    <span className={value > 0 ? 'up' : 'down'}>
      {value > 0 ? '▲' : '▼'} {Math.abs(value).toLocaleString()}
    </span>
  );
}

function PostCard({ post }) {
  const [missing, setMissing] = useState(false);
  return (
    <Link to={`/profile/${post.target_id}`} className="latest-post" title={post.caption || undefined}>
      <div className="latest-picture">
        {missing
          ? <span>No picture saved</span>
          : <img src={`media://${post.platform}/${post.post_id}.jpg`} alt="" loading="lazy" onError={() => setMissing(true)} />}
        {post.is_new ? <b>New</b> : null}
      </div>
      <strong>{post.username}</strong>
      <small title={formatTime(post.taken_at)}>{formatAgo(post.taken_at)}</small>
    </Link>
  );
}

function HistoryNote({ account, accounts, auto }) {
  const { points } = account;
  if (Date.now() - points[0].time > 7 * DAY_MS) return null;
  const due = accounts.map((a) => a.next_due_at).filter(Boolean).sort()[0];
  const next = due && new Date(due);
  return (
    <p className="muted chart-note">
      History started {formatDay(points[0].time)}, so changes are still small.{' '}
      {auto
        ? next && (next < Date.now() ? 'The next check is due now.' : `The next check is ${formatDay(next)} at ${formatClock(next)}, if the app is open.`)
        : <>Automatic checks are off. Turn them on in <Link to="/settings">Settings</Link> to build it up.</>}
    </p>
  );
}

function FollowerChart({ account }) {
  const { points } = account;
  const sameDay = points[points.length - 1].time - points[0].time < 2 * DAY_MS;
  return (
    <ResponsiveContainer width="100%" height={250}>
      <LineChart data={points} margin={{ top: 8, right: 16, bottom: 0, left: 0 }}>
        <CartesianGrid stroke="#262626" vertical={false} />
        <XAxis
          dataKey="time"
          type="number"
          scale="time"
          domain={['dataMin', 'dataMax']}
          tickFormatter={sameDay ? formatClock : formatDay}
          minTickGap={48}
          stroke="#363636"
          tick={{ fill: '#a8a8a8', fontSize: 12 }}
          tickLine={false}
        />
        <YAxis
          domain={['auto', 'auto']}
          allowDecimals={false}
          tickFormatter={formatCount}
          width={70}
          tick={{ fill: '#a8a8a8', fontSize: 12 }}
          axisLine={false}
          tickLine={false}
        />
        <Tooltip
          labelFormatter={formatTime}
          formatter={(value) => [formatCount(value), 'Followers']}
          cursor={{ stroke: '#4a4a4a' }}
          contentStyle={{ background: '#1a1a1a', border: '1px solid #363636', borderRadius: 8 }}
          itemStyle={{ color: '#f5f5f5' }}
        />
        <Line
          type="linear"
          dataKey="followers"
          stroke="#0095f6"
          strokeWidth={2}
          dot={points.length <= 30 ? { r: 4, fill: '#0095f6', stroke: '#121212', strokeWidth: 2 } : false}
          activeDot={{ r: 6, stroke: '#121212', strokeWidth: 2 }}
          isAnimationActive={false}
        />
      </LineChart>
    </ResponsiveContainer>
  );
}

function Dashboard() {
  const [data, setData] = useState(null);
  const [selectedId, setSelectedId] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    const load = async () => {
      try {
        const [stats, snapshots, activity, targets, posts, follows, settings] = await Promise.all([
          window.api.getStats(),
          window.api.getFollowerHistory(),
          window.api.getActivity(),
          window.api.getTargets(),
          window.api.getLatestPosts(),
          window.api.getFollowEvents(null),
          window.api.getSettings(),
        ]);
        const history = groupByTarget(snapshots);
        const accounts = targets
          .map((t) => toAccount(t, history.get(t.id)))
          .sort((a, b) => (b.last?.followers ?? -1) - (a.last?.followers ?? -1));
        setData({ stats, activity, accounts, posts, follows: follows.slice(0, 8), auto: settings.autoPolling });
        setError(null);
      } catch (err) {
        setError(err.message);
      }
    };
    load();
    const timer = setInterval(load, REFRESH_MS);
    return () => clearInterval(timer);
  }, []);

  const { stats, activity = [], accounts = [], posts = [], follows = [], auto } = data || {};
  const charted = accounts.filter((a) => a.last);
  const selected = charted.find((a) => a.id === selectedId) || charted[0];
  const compared = accounts.filter((a) => a.total != null);
  const total = compared.length ? compared.reduce((sum, a) => sum + a.total, 0) : null;
  const active = accounts.filter((a) => (a.status || 'active') === 'active').length;
  const failed = activity.filter((run) => run.status !== 'ok').length;
  const mixed = new Set(accounts.map((a) => a.platform)).size > 1;

  return (
    <div className="dashboard">
      <div className="header">
        <h2 className="page-title">Dashboard</h2>
        {stats?.lastPoll && (
          <p className="muted" title={formatTime(stats.lastPoll)}>Last check {formatAgo(stats.lastPoll)}</p>
        )}
      </div>

      {error && <p className="ig-error" role="alert">Could not load the dashboard: {error}</p>}

      <div className="stats-grid panel">
        <div>
          <h3>Followers, all targets</h3>
          <p className="stat-value">{formatCount(stats?.totalFollowers)}</p>
          <small>{total == null ? 'Changes show after a second check' : <><Change value={total} /> since first check</>}</small>
        </div>
        <div>
          <h3>Targets</h3>
          <p className="stat-value">{formatCount(stats?.totalTargets)}</p>
          <small>{data && `${active} active`}</small>
        </div>
        <div>
          <h3>Saved posts</h3>
          <p className="stat-value">{formatCount(stats?.totalPosts)}</p>
          <small>{data && `${stats.weekPosts} posted in the last 7 days`}</small>
        </div>
        <div>
          <h3>Failed checks</h3>
          <p className="stat-value">{data ? failed : '—'}</p>
          <small>{data && `in the last ${activity.length}`}</small>
        </div>
      </div>

      <div className="dashboard-row">
        <section className="panel">
          <div className="panel-title"><h3>Latest posts</h3></div>
          {data && posts.length === 0 && (
            <p className="muted">No posts saved yet. Open <Link to="/targets">Targets</Link> and get posts for all of them.</p>
          )}
          <div className="latest-posts">{posts.map((p) => <PostCard key={p.id} post={p} />)}</div>
        </section>

        <section className="panel">
          <div className="panel-title"><h3>Follow changes</h3></div>
          {data && follows.length === 0 && (
            <p className="muted">
              None recorded yet. Instagram only shows follower lists to people who are logged in, so this needs a
              check from the <Link to="/follows">Follows page</Link>.
            </p>
          )}
          <ul className="activity-list">
            {follows.map((e) => (
              <li key={e.id}>
                <span className={e.event === 'follow' ? 'up' : 'down'} aria-hidden="true">{e.event === 'follow' ? '+' : '−'}</span>
                <div><p title={e.sentence}>{e.sentence}</p></div>
                <time dateTime={e.detected_at} title={formatTime(e.detected_at)}>{formatAgo(e.detected_at)}</time>
              </li>
            ))}
          </ul>
        </section>
      </div>

      <div className="dashboard-row">
        <section className="panel">
          <div className="panel-title">
            <h3>Follower history</h3>
            {charted.length > 1 && (
              <select aria-label="Account" value={selected.id} onChange={(e) => setSelectedId(Number(e.target.value))}>
                {charted.map((a) => (
                  <option key={a.id} value={a.id}>{mixed ? `${a.platform}: ` : ''}{a.username}</option>
                ))}
              </select>
            )}
          </div>
          {data && !selected && (
            <p className="muted">No follower counts yet. <Link to="/targets">Add a target</Link>, then run the scheduler.</p>
          )}
          {selected && <FollowerChart account={selected} />}
          {selected && <HistoryNote account={selected} accounts={accounts} auto={auto} />}
        </section>

        <section className="panel">
          <div className="panel-title"><h3>Recent activity</h3></div>
          {data && activity.length === 0 && <p className="muted">No checks have run yet.</p>}
          <ul className="activity-list">
            {activity.map((run) => (
              <li key={run.id}>
                <span className={run.status === 'ok' ? 'up' : 'down'} aria-hidden="true">{run.status === 'ok' ? '✓' : '✕'}</span>
                <div>
                  <p>{run.status === 'ok' ? 'Checked' : 'Failed:'} {run.username || run.platform}</p>
                  {run.error && <small title={run.error}>{run.error}</small>}
                </div>
                <time dateTime={run.started_at} title={formatTime(run.started_at)}>{formatAgo(run.started_at)}</time>
              </li>
            ))}
          </ul>
        </section>
      </div>

      <section className="panel">
        <div className="panel-title"><h3>Accounts</h3></div>
        {data && accounts.length === 0 ? (
          <p className="muted">No targets yet. <Link to="/targets">Add one</Link> to start.</p>
        ) : (
          <div className="table-scroll">
            <table className="accounts-table">
              <thead>
                <tr>
                  <th>Account</th>
                  <th className="number">Followers</th>
                  <th className="number">Last change</th>
                  <th className="number">Since first check</th>
                  <th className="number">Saved posts</th>
                  <th>Status</th>
                  <th>Checked</th>
                </tr>
              </thead>
              <tbody>
                {accounts.map((a) => (
                  <tr key={a.id}>
                    <td>
                      <Link to={`/profile/${a.id}`} className="account">
                        <InstagramAvatar
                          targetId={a.id}
                          username={a.username}
                          version={a.snapshot_id}
                          hasPhoto={Boolean(a.has_avatar)}
                          size={32}
                        />
                        <span>{a.username}{mixed && <small>{a.platform}</small>}</span>
                      </Link>
                    </td>
                    <td className="number">{formatCount(a.last?.followers)}</td>
                    <td className="number"><Change value={a.change} /></td>
                    <td className="number"><Change value={a.total} /></td>
                    <td className="number">{formatCount(a.saved_posts)}</td>
                    <td><span className={`ig-tag ${a.status || 'active'}`}>{(a.status || 'active').replace(/_/g, ' ')}</span></td>
                    <td className="muted" title={a.last && formatTime(a.last.time)}>{a.last ? formatAgo(a.last.time) : 'Never'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}

export default Dashboard;
