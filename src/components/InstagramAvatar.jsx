import React, { useState } from 'react';

export const formatCount = (n) =>
  n == null || n < 0
    ? '—'
    : new Intl.NumberFormat('en', { notation: n >= 10000 ? 'compact' : 'standard', maximumFractionDigits: 1 }).format(n);

export default function InstagramAvatar({ targetId, username, version, hasPhoto, size }) {
  const src = hasPhoto ? `media://avatar/${targetId}?v=${version}` : null;
  const [failed, setFailed] = useState(null);
  const style = { width: size, height: size, fontSize: size * 0.4 };

  if (src && failed !== src) {
    return <img className="ig-avatar" style={style} src={src} alt="" onError={() => setFailed(src)} />;
  }
  return <div className="ig-avatar" style={style}>{username[0].toUpperCase()}</div>;
}
