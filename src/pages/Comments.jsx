import React, { useCallback, useEffect, useState } from 'react';
import InstagramAvatar from '../components/InstagramAvatar';
import InstagramLogin from '../components/InstagramLogin';

function Comments({ shortcode, onLogin }) {
  const [comments, setComments] = useState([]);
  const [next, setNext] = useState(null);
  const [status, setStatus] = useState('loading');
  const [error, setError] = useState(null);
  const [loginNeeded, setLoginNeeded] = useState(false);
  const [limited, setLimited] = useState(false);

  const load = useCallback(
    async (cursor, isActive = () => true) => {
      setStatus('loading');
      setError(null);
      const result = await window.api.getComments(shortcode, cursor);
      if (!isActive()) return;
      if (result.ok) {
        setComments((current) => {
          const known = new Set(cursor ? current.map((c) => c.id) : []);
          return [...(cursor ? current : []), ...result.comments.filter((c) => !known.has(c.id))];
        });
        setNext(result.next);
        setLimited(Boolean(result.limited));
      }
      setError(result.ok ? null : result.error);
      setLoginNeeded(Boolean(result.loginNeeded));
      setStatus('done');
    },
    [shortcode]
  );

  useEffect(() => {
    let active = true;
    load(null, () => active);
    return () => {
      active = false;
    };
  }, [load]);

  return (
    <div className="comments">
      <h3>Comments</h3>
      {/* Comments are read through this hidden Instagram page. */}
      <InstagramLogin />
      {limited && <p className="posts-note" style={{ color: '#ffb000', marginBottom: '10px' }}>📝 Showing a few public comments (log in for full thread)</p>}
      {comments.map((c) => (
        <div className="comment" key={c.id}>
          <InstagramAvatar username={c.username || '?'} size={32} />
          <div>
            <p><strong>{c.username}</strong> {c.text}</p>
            <small>
              {new Date(c.time).toLocaleDateString()}
              {c.likes > 0 && ` · ❤️ ${c.likes}`}
              {c.replies > 0 && ` · ${c.replies} ${c.replies === 1 ? 'reply' : 'replies'}`}
            </small>
          </div>
        </div>
      ))}
      {status === 'loading' && <p className="posts-note">Loading comments…</p>}
      {error && <p className="posts-note" role="alert">{error}</p>}
      {status === 'done' && !error && comments.length === 0 && <p className="posts-note">No comments.</p>}
      {status === 'done' && error && loginNeeded && (
        <button className="btn btn-primary live-action" onClick={onLogin}>Log in to Instagram</button>
      )}
      {status === 'done' && (next || error) && !limited && (
        <button className="btn btn-primary" onClick={() => load(error && !comments.length ? null : next)}>
          {error ? 'Try again' : 'More comments'}
        </button>
      )}
      {limited && loginNeeded && (
        <button className="btn btn-primary live-action" onClick={onLogin}>Log in for more comments</button>
      )}
    </div>
  );
}

export default Comments;
