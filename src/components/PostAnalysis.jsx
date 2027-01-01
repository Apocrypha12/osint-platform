import React, { useEffect, useState } from 'react';
import { formatCount } from './InstagramAvatar';

// Counts over the posts already saved for this target; nothing is fetched.
function PostAnalysis({ targetId }) {
  const [data, setData] = useState(null);

  useEffect(() => {
    let live = true;
    window.api.analysis(targetId).then((result) => live && setData(result)).catch(() => live && setData(null));
    return () => { live = false; };
  }, [targetId]);

  if (!data || !data.posts) return null;
  const peak = Math.max(1, ...Object.values(data.by_weekday));
  const hourPeak = Math.max(1, ...Object.values(data.by_hour));

  return (
    <section className="panel">
      <p className="posts-note">
        {data.posts} saved posts from {data.first_post} to {data.last_post}
        {data.avg_days_between_posts != null && <>, about one every {data.avg_days_between_posts} days</>}.
        {' '}{formatCount(data.likes)} likes and {formatCount(data.comments)} comments in total.
      </p>
      <div style={{ display: 'flex', gap: 32, flexWrap: 'wrap', marginTop: 16 }}>
        <div>
          <p className="posts-note">Posts by weekday (UTC)</p>
          {Object.entries(data.by_weekday).map(([day, n]) => (
            <div key={day} style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 12 }}>
              <span style={{ width: 28 }}>{day}</span>
              <span style={{ background: '#0095f6', height: 8, width: (n / peak) * 160, borderRadius: 4 }} />
              <span>{n}</span>
            </div>
          ))}
        </div>
        <div>
          <p className="posts-note">Posts by hour (UTC)</p>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(12, 14px)', gap: 3 }}>
            {Object.entries(data.by_hour).map(([hour, n]) => (
              <span
                key={hour}
                title={`${hour}:00 - ${n} post(s)`}
                style={{ height: 14, background: '#0095f6', opacity: 0.15 + 0.85 * (n / hourPeak), borderRadius: 2 }}
              />
            ))}
          </div>
        </div>
        {data.hashtags.length > 0 && (
          <div style={{ flex: 1, minWidth: 200 }}>
            <p className="posts-note">Most used hashtags</p>
            <p style={{ display: 'flex', flexWrap: 'wrap', gap: '4px 10px', fontSize: 13 }}>
              {data.hashtags.map((h) => (
                <span key={h.tag} style={{ overflowWrap: 'anywhere', minWidth: 0 }}>
                  {h.tag} <span className="ig-muted">{h.count}</span>
                </span>
              ))}
            </p>
          </div>
        )}
      </div>
    </section>
  );
}

export default PostAnalysis;
