import React, { useEffect, useState } from 'react';

// Accounts with the same username elsewhere. Results stay saved, so the page shows them without searching again.
function OtherAccounts({ username, displayName }) {
  const [findings, setFindings] = useState(null);
  const [busy, setBusy] = useState(false);
  const [progress, setProgress] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    window.api.usernames.saved(username).then((saved) => active && setFindings(saved)).catch((e) => active && setError(e.message));
    const off = window.api.usernames.onProgress((now) => now.username === username && setProgress(now));
    return () => {
      active = false;
      off();
    };
  }, [username]);

  const search = async () => {
    setBusy(true);
    setError(null);
    setProgress(null);
    try {
      const result = await window.api.usernames.search(username, displayName || '');
      setFindings(result);
      if (result.problems.length) setError(`Part of the search failed: ${result.problems.join(' ')}`);
    } catch (e) {
      setError(e.message);
    }
    setBusy(false);
  };

  const accounts = findings?.accounts || [];
  const group = (title, list) => list.length > 0 && (
    <div className="account-group" key={title}>
      <h4>{title}</h4>
      <ul>
        {list.map((a) => (
          <li key={a.url}>
            <button onClick={() => window.api.usernames.open(a.url)} title={a.url}>{a.site}</button>
            {a.new && <span className="ig-tag">New</span>}
            {!a.seen && <span className="ig-muted">not seen last time</span>}
            {a.reasons.length > 0 && <small>{a.reasons.join(', ')}</small>}
          </li>
        ))}
      </ul>
    </div>
  );

  return (
    <section className="panel other-accounts">
      <div className="other-head">
        <h3>Same username on other sites</h3>
        {busy
          ? <button className="ig-btn" onClick={() => window.api.usernames.stop()}>Stop</button>
          : <button className="ig-btn" onClick={search}>{findings?.checked_at ? 'Search again' : 'Search'}</button>}
      </div>
      {busy && (
        <p className="ig-muted" role="status">
          {!progress && 'Starting…'}
          {progress && progress.done < progress.total && `${progress.done} of ${progress.total} sites checked, ${progress.found} found so far.`}
          {progress && progress.done >= progress.total && 'Checking the finds more closely. This takes about 2 minutes in all.'}
        </p>
      )}
      {error && <p className="ig-error" role="alert">{error}</p>}
      {!busy && findings && !findings.checked_at && <p className="ig-muted">Not searched yet. It takes about 2 minutes.</p>}
      {findings?.checked_at && (
        <p className="ig-muted">
          {accounts.length} found, last searched {new Date(findings.checked_at).toLocaleString()}. Sharing a username does
          not prove it is the same person, and a profile can be copied.
        </p>
      )}
      {group('Same person: strong signs', accounts.filter((a) => a.same))}
      {group('Likely: one more sign than the username', accounts.filter((a) => a.likely && !a.same))}
      {group('Possible: only the username matches', accounts.filter((a) => !a.likely))}
    </section>
  );
}

export default OtherAccounts;
