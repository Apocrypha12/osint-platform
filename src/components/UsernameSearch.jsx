import React, { useEffect, useState } from 'react';

// Finds the same username on other sites. A shared name is a lead, not proof it is the same person.
function UsernameSearch({ username }) {
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);

  const [progress, setProgress] = useState(null);

  useEffect(() => window.api.usernames.onProgress(setProgress), []);

  const search = async () => {
    setBusy(true);
    setResult(null);
    setProgress(null);
    try {
      setResult(await window.api.usernames.search(username));
    } catch (error) {
      setResult({ ok: false, error: error.message });
    }
    setBusy(false);
  };
  const found = result?.found || progress?.found || [];

  return (
    <section style={{ margin: '16px 0' }}>
      <button className="ig-btn" disabled={busy} onClick={search}>
        {busy ? 'Searching other sites…' : `Find "${username}" on other sites`}
      </button>
      {busy && (
        <>
          {' '}
          <button className="ig-btn" onClick={() => window.api.usernames.stop()}>Stop</button>
          <p className="posts-note" role="status">
            {progress ? `${progress.done} of ${progress.total} sites checked, ${found.length} found so far.` : 'Starting…'}
          </p>
        </>
      )}
      {result && !result.ok && <p className="posts-note" role="alert">{result.error}</p>}
      {result && result.ok && (
        <p className="posts-note" role="status">
          {found.length} account(s) use this name, out of {result.checked} of {result.total} sites checked
          ({result.unanswered} did not answer). The same name can belong to different people.
        </p>
      )}
      <ul style={{ columns: 3, listStyle: 'none', padding: 0 }}>
        {found.map((f) => (
          <li key={f.site}>
            <button
              onClick={() => window.api.usernames.open(f.url)}
              style={{ background: 'none', border: 0, color: '#0095f6', cursor: 'pointer', padding: '2px 0' }}
            >
              {f.site}
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}

export default UsernameSearch;
