import React, { useEffect, useState } from 'react';
import Comments from './Comments';

function PostViewer({ post, files, busy, onClose, onDownload, onOpenLive, onLogin }) {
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

  const src = `media://${post.platform}/${files[index]}`;

  return (
    <div className="viewer" role="dialog" aria-modal="true" aria-label="Post" onClick={onClose}>
      <div className="viewer-box" onClick={(event) => event.stopPropagation()}>
        <div className="viewer-main">
          <div className="viewer-media">
            {src.endsWith('.mp4') ? (
              <video key={src} src={src} controls autoPlay />
            ) : (
              <img src={src} alt={post.caption || 'Post'} />
            )}
          </div>
          {files.length > 1 && (
            <div className="viewer-nav">
              <button className="btn btn-primary" disabled={index === 0} onClick={() => step(-1)}>Previous</button>
              <span>{index + 1} of {files.length}</span>
              <button className="btn btn-primary" disabled={index === files.length - 1} onClick={() => step(1)}>Next</button>
            </div>
          )}
          {post.caption && <p className="viewer-caption">{post.caption}</p>}
          <div className="viewer-nav">
            <button className="btn btn-primary" disabled={busy} onClick={() => onDownload(post.post_id)}>
              {files.length > 1 ? `Download all ${files.length}` : 'Download'}
            </button>
            <button className="btn btn-primary" onClick={onOpenLive}>Show on Instagram</button>
            <button className="btn btn-primary" onClick={onClose}>Close</button>
          </div>
        </div>
        <Comments shortcode={post.post_id} onLogin={onLogin} />
      </div>
    </div>
  );
}

export default PostViewer;
