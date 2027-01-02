import React, { useState, useEffect } from 'react';
import PostViewer from './PostViewer';
import { formatCount } from '../components/InstagramAvatar';

const REFRESH_MS = 3000;
const savedFiles = (post) => JSON.parse(post.media_urls || '[]');

// Instagram marks carousels and videos in a tile's top-right corner.
function PostBadge({ files }) {
  if (files.length > 1) {
    return (
      <svg className="ig-badge" viewBox="0 0 24 24" role="img" aria-label={`${files.length} items`}>
        <rect x="3" y="7" width="14" height="14" rx="3" />
        <path d="M8 3h10a3 3 0 0 1 3 3v10h-2V6a1 1 0 0 0-1-1H8z" />
      </svg>
    );
  }
  if (files[0]?.endsWith('.mp4')) {
    return (
      <svg className="ig-badge" viewBox="0 0 24 24" role="img" aria-label="Video">
        <path d="M6 4l14 8-14 8z" />
      </svg>
    );
  }
  return null;
}

function PostGrid({ targetId, platform, total, owner, onOpen, onDownload, busy }) {
  const [posts, setPosts] = useState([]);
  const [runningFor, setRunningFor] = useState(null);
  const [message, setMessage] = useState(null);
  const [viewing, setViewing] = useState(null);
  const [paid, setPaid] = useState(false);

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
    window.api.getTargets().then((targets) => {
      if (active) setPaid(targets.find((t) => t.id === targetId)?.provider_override ? 'HikerAPI' : null);
    });
    const timer = setInterval(refresh, REFRESH_MS);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [targetId]);

  const isInstagram = platform === 'instagram';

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
        <h3>Posts ({total > 0 ? `${formatCount(posts.length)} of ${formatCount(total)}` : posts.length} saved)</h3>
        {running ? (
          <button className="btn btn-danger" onClick={() => window.api.stopScheduler()}>Stop</button>
        ) : (
          <button className="btn btn-primary" onClick={fetchPosts}>
            {posts.length ? 'Get more posts' : 'Get all posts'}
          </button>
        )}
      </div>
      {isInstagram && !paid && !running && posts.length > 0 && total > posts.length && (
        <p className="posts-note">
          Get more posts looks for the rest. Instagram hides some posts from visitors who are not logged in, so the
          number saved can stay below the total.
        </p>
      )}
      {paid && !running && (
        <p className="posts-note">This target goes through {paid}, which charges for reading posts.</p>
      )}
      {running && <p className="posts-note">Getting posts, about 3 seconds each. They appear here as they arrive.</p>}
      {message && <p className="posts-note">{message}</p>}
      <div className="photo-grid">
        {posts.map((post) => (
          <div key={post.id} className="photo-card">
            <button className="photo-open" title={post.caption || ''} onClick={() => {
              if (savedFiles(post).length) setViewing(post);
              else if (isInstagram) onOpen(post.url);
              else window.api.openSavedPost(post.id);
            }}>
              <Cover post={post} />
              <PostBadge files={savedFiles(post)} />
              <span>
                <b>♥ {formatCount(post.like_count)}</b>
                <b>💬 {formatCount(post.comment_count)}</b>
              </span>
            </button>
            {isInstagram && (
              <button className="photo-download" disabled={busy} onClick={() => onDownload(post.post_id)}>
                Download
              </button>
            )}
          </div>
        ))}
      </div>
      {viewing && (
        <PostViewer
          key={viewing.id}
          post={viewing}
          owner={owner}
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

function Cover({ post }) {
  const [missing, setMissing] = useState(false);
  if (missing) return <em className="photo-text">{post.caption || 'No photo'}</em>;
  return <img src={`media://${post.platform}/${post.post_id}.jpg`} alt={post.caption || 'Post'} loading="lazy" onError={() => setMissing(true)} />;
}

export default PostGrid;
