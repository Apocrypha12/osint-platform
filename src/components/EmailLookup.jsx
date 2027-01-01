import React, { useState } from 'react';
import EvidenceList from './EvidenceList';

// Finds the sites an email address is registered on. Sites may show the address to nobody; results are leads, not proof.
function EmailLookup() {
  const [email, setEmail] = useState('');
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);

  const search = async (event) => {
    event.preventDefault();
    setBusy(true);
    setResult(null);
    try {
      setResult(await window.api.emails.search(email.trim()));
    } catch (error) {
      setResult({ ok: false, error: error.message });
    }
    setBusy(false);
  };

  return (
    <section style={{ margin: '16px 0' }}>
      <form className="ig-add" onSubmit={search}>
        <input
          className="grow"
          type="email"
          aria-label="Email address"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="Email address to check on sites"
          required
        />
        <button className="ig-btn" disabled={busy}>{busy ? 'Checking sites…' : 'Check email'}</button>
      </form>
      {busy && <p className="posts-note" role="status">This takes about 10 seconds.</p>}
      {result && !result.ok && <p className="ig-error" role="alert">{result.error}</p>}
      {result && result.ok && (
        <>
          <p className="posts-note" role="status">
            Registered on {result.found.length} site(s), out of {result.answered} that answered
            ({result.rate_limited.length} rate limited, {result.total} checked in total).
          </p>
          <ul style={{ columns: 3, listStyle: 'none', padding: 0 }}>
            {result.found.map((f) => (
              <li key={f.site}>
                {f.site}
                {f.recovery_email && <span className="ig-muted"> · recovery {f.recovery_email}</span>}
                {f.recovery_phone && <span className="ig-muted"> · phone {f.recovery_phone}</span>}
              </li>
            ))}
          </ul>
          <EvidenceList graph={result.graph} changes={result.changes} />
          {result.gravatar?.exists && (
            <p className="posts-note">
              Has a public Gravatar picture at {result.gravatar.avatar_url}
            </p>
          )}
        </>
      )}
    </section>
  );
}

export default EmailLookup;
