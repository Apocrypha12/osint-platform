import React, { useState, useEffect } from 'react';
import PostViewer from './PostViewer';

const REFRESH_MS = 3000;
const formatCount = (n) => (n == null || n < 0 ? '—' : n.toLocaleString());

const savedFiles = (post) => JSON.parse(post.media_urls || '[]');

function PostGrid({ targetId, onOpen, onDownload, busy }) {
  const [posts, setPosts] = useState([]);
  const [runningFor, setRunningFor] = useState(null);
  const [message, setMessage] = useState(null);
  const [viewing, setViewing] = useState(null);

  useEffect(() => {
    let active = true;
    const refresh = async () => {
      const [saved, target] = await Promise.all([
        window.api.getPosts(targetId),
        window.api.getPostsTarget(),
      ]);
      if (!active) return;
      setPosts(saved);
      setRunningFor(target);
    };
    setMessage(null);
    refresh();
    const timer = setInterval(refresh, REFRESH_MS);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [targetId]);

  const fetchPosts = async () => {
    setMessage(null);
    setRunningFor(targetId);
    const result = await window.api.fetchPosts(targetId);
    setRunningFor(null);
    setPosts(await window.api.getPosts(targetId));
    setMessage(result.output || 'Stopped. The posts saved so far are kept.');
  };

  const running = runningFor === targetId;

  return (
    <div className="section">
      <div className="posts-header">
        <h3>Posts ({posts.length} saved)</h3>
        {running ? (
          <button className="btn btn-danger" onClick={() => window.api.stopScheduler()}>Stop</button>
        ) : (
          <button className="btn btn-primary" onClick={fetchPosts}>
            {posts.length ? 'Get more posts' : 'Get all posts'}
          </button>
        )}
      </div>
      {running && <p className="posts-note">Getting posts, about 3 seconds each. They appear here as they arrive.</p>}
      {message && <p className="posts-note">{message}</p>}
      <div className="photo-grid">
        {posts.map((post) => (
          <div key={post.id} className="photo-card">
            <button className="photo-open" title={post.caption || ''} onClick={() => (savedFiles(post).length ? setViewing(post) : onOpen(post.url))}>
              <img src={`media://${post.platform}/${post.post_id}.jpg`} alt={post.caption || 'Post'} loading="lazy" />
              {savedFiles(post).length > 1 && <em className="photo-count">{savedFiles(post).length}</em>}
              <span>
                {new Date(post.taken_at).toLocaleDateString()} · ❤️ {formatCount(post.like_count)} · 💬{' '}
                {formatCount(post.comment_count)}
              </span>
            </button>
            <button className="photo-download" disabled={busy} onClick={() => onDownload(post.post_id)}>
              Download
            </button>
          </div>
        ))}
      </div>
      {viewing && (
        <PostViewer
          key={viewing.id}
          post={viewing}
          files={savedFiles(viewing)}
          busy={busy}
          onClose={() => setViewing(null)}
          onDownload={onDownload}
          onOpenLive={() => {
            setViewing(null);
            onOpen(viewing.url);
          }}
          onLogin={() => {
            setViewing(null);
            onOpen('https://www.instagram.com/accounts/login/');
          }}
        />
      )}
    </div>
  );
}

export default PostGrid;
