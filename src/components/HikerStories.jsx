import React, { useState } from 'react';

// Stories and highlights without a login. Nothing is requested until a button is clicked.
function HikerStories({ targetId }) {
  const [highlights, setHighlights] = useState(null);
  const [next, setNext] = useState(null);
  const [shown, setShown] = useState(null);
  const [viewing, setViewing] = useState(null);
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);

  const ask = async (request, done) => {
    setBusy(true);
    setMessage('Loading…');
    const result = await request();
    setBusy(false);
    setMessage(result.ok ? result.output || '' : result.error);
    if (result.ok) done(result);
  };

  const open = (title, request) =>
    ask(request, (result) => {
      setShown({ title, set: result.set, items: result.items });
      setViewing(null);
    });

  const listHighlights = (cursor) =>
    ask(
      () => window.api.hiker.highlights(targetId, cursor),
      (result) => {
        setHighlights((current) => [...(cursor ? current : []), ...result.highlights]);
        setNext(result.next);
        if (!result.highlights.length && !cursor) setMessage('No highlights.');
      }
    );

  return (
    <section style={{ margin: '16px 0' }}>
      <button className="ig-btn primary" disabled={busy} onClick={() => open('Stories', () => window.api.hiker.stories(targetId))}>
        Show 24-hour stories
      </button>{' '}
      <button className="ig-btn" disabled={busy} onClick={() => listHighlights(null)}>
        Show highlights
      </button>
      <small className="ig-muted"> Each click uses paid HikerAPI requests.</small>

      {highlights && highlights.length > 0 && (
        <div style={{ display: 'flex', gap: 16, overflowX: 'auto', padding: '12px 0' }}>
          {highlights.map((h) => (
            <button
              key={h.id}
              disabled={busy}
              onClick={() => open(h.title, () => window.api.hiker.highlight(targetId, h.id))}
              style={{ background: 'none', border: 0, color: 'inherit', cursor: 'pointer', width: 84, flex: 'none' }}
            >
              {h.cover ? (
                <img src={h.cover} alt="" width={72} height={72} style={{ borderRadius: '50%', objectFit: 'cover' }} />
              ) : (
                <span style={{ display: 'block', width: 72, height: 72, borderRadius: '50%', background: '#262626', margin: '0 auto' }} />
              )}
              <small>{h.title}</small>
            </button>
          ))}
          {next && (
            <button className="ig-btn" disabled={busy} onClick={() => listHighlights(next)}>
              More
            </button>
          )}
        </div>
      )}

      {message && <p className="posts-note" role="status">{message}</p>}

      {shown && (
        <>
          <h3>
            {shown.title} ({shown.items.length})
          </h3>
          {shown.items.length === 0 && <p className="posts-note">Nothing posted in the last 24 hours.</p>}
          {viewing &&
            (viewing.video ? (
              <video key={viewing.src} src={viewing.src} controls autoPlay style={{ maxHeight: '70vh', maxWidth: '100%' }} />
            ) : (
              <img src={viewing.src} alt="" style={{ maxHeight: '70vh', maxWidth: '100%' }} />
            ))}
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
            {shown.items.map((item) => (
              <button key={item.src} onClick={() => setViewing(item)} style={{ background: 'none', border: 0, color: 'inherit', cursor: 'pointer', padding: 0 }}>
                <img src={item.thumb} alt={item.date} width={110} height={196} style={{ objectFit: 'cover' }} />
                <small style={{ display: 'block' }}>{item.video ? '▶ ' : ''}{item.date}</small>
              </button>
            ))}
          </div>
          {shown.items.length > 0 && (
            <button className="ig-btn" disabled={busy} onClick={() => ask(() => window.api.hiker.download(shown.set), () => {})}>
              Download all {shown.items.length}
            </button>
          )}
        </>
      )}
    </section>
  );
}

export default HikerStories;
