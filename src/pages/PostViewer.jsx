import React, { useEffect, useState } from 'react';
import Comments from './Comments';
import { platformName } from '../components/platforms';
import InstagramAvatar, { formatCount } from '../components/InstagramAvatar';

function PostViewer({ post, owner, files, busy, onClose, onDownload, onOpenLive, onLogin }) {
  const [index, setIndex] = useState(0);
  const step = (by) => setIndex((i) => Math.min(files.length - 1, Math.max(0, i + by)));

  useEffect(() => {
    const onKey = (event) => {
      if (event.key === 'Escape') onClose();
      if (event.key === 'ArrowRight') step(1);
      if (event.key === 'ArrowLeft') step(-1);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });

  const isInstagram = post.platform === 'instagram';
  const src = `media://${post.platform}/${files[index]}`;

  return (
    <div className="viewer" role="dialog" aria-modal="true" aria-label="Post" onClick={onClose}>
      <button className="ig-close" aria-label="Close" onClick={onClose}>×</button>
      <div className="viewer-box" onClick={(event) => event.stopPropagation()}>
        <div className="viewer-media">
          {src.endsWith('.mp4') ? (
            <video key={src} src={src} controls autoPlay />
          ) : (
            <img src={src} alt={post.caption || 'Post'} />
          )}
          {index > 0 && (
            <button className="ig-arrow left" aria-label="Previous" onClick={() => step(-1)}>‹</button>
          )}
          {index < files.length - 1 && (
            <button className="ig-arrow right" aria-label="Next" onClick={() => step(1)}>›</button>
          )}
          {files.length > 1 && <span className="ig-page">{index + 1} / {files.length}</span>}
        </div>
        <div className="ig-side">
          <div className="ig-post-head">
            <InstagramAvatar {...owner} size={32} />
            <b>{owner.username}</b>
          </div>
          <div className="ig-post-scroll">
            {post.caption && (
              <p className="ig-caption"><b>{owner.username}</b> {post.caption}</p>
            )}
            {isInstagram && <Comments shortcode={post.post_id} onLogin={onLogin} />}
          </div>
          <div className="ig-post-foot">
            <b>♡ {formatCount(post.like_count)} likes · {formatCount(post.comment_count)} comments</b>
            <div className="ig-muted">{new Date(post.taken_at).toLocaleDateString(undefined, { dateStyle: 'long' })}</div>
            <div className="ig-actions">
              {isInstagram && (
                <button className="ig-btn primary" disabled={busy} onClick={() => onDownload(post.post_id)}>
                  {files.length > 1 ? `Download all ${files.length}` : 'Download'}
                </button>
              )}
              <button className="ig-btn" onClick={isInstagram ? onOpenLive : () => window.api.openSavedPost(post.id)}>
                Show on {platformName(post.platform)}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default PostViewer;
