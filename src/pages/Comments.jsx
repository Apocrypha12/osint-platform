import React, { useCallback, useEffect, useState } from 'react';

function Comments({ shortcode }) {
  const [comments, setComments] = useState([]);
  const [next, setNext] = useState(null);
  const [status, setStatus] = useState('loading');
  const [error, setError] = useState(null);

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
      }
      setError(result.ok ? null : result.error);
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
      {comments.map((c) => (
        <div className="comment" key={c.id}>
          <p><strong>{c.username}</strong> {c.text}</p>
          <small>
            {new Date(c.time).toLocaleDateString()}
            {c.likes > 0 && ` · ❤️ ${c.likes}`}
            {c.replies > 0 && ` · ${c.replies} ${c.replies === 1 ? 'reply' : 'replies'}`}
          </small>
        </div>
      ))}
      {status === 'loading' && <p className="posts-note">Loading comments…</p>}
      {error && <p className="posts-note" role="alert">{error}</p>}
      {status === 'done' && !error && comments.length === 0 && <p className="posts-note">No comments.</p>}
      {status === 'done' && (next || error) && (
        <button className="btn btn-primary" onClick={() => load(error && !comments.length ? null : next)}>
          {error ? 'Try again' : 'More comments'}
        </button>
      )}
    </div>
  );
}

export default Comments;
