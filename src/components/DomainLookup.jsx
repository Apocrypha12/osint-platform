import React, { useState } from 'react';

// Public registration, DNS and certificate records. Subdomains come from certificate logs, so they may be old.
function DomainLookup() {
  const [domain, setDomain] = useState('');
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);

  const lookup = async (event) => {
    event.preventDefault();
    setBusy(true);
    setResult(null);
    try {
      setResult(await window.api.domains.lookup(domain.trim()));
    } catch (error) {
      setResult({ ok: false, error: error.message });
    }
    setBusy(false);
  };

  return (
    <section style={{ margin: '16px 0' }}>
      <form className="ig-add" onSubmit={lookup}>
        <input
          className="grow"
          aria-label="Domain"
          value={domain}
          onChange={(e) => setDomain(e.target.value)}
          placeholder="Domain to look up, such as example.com"
          required
        />
        <button className="ig-btn" disabled={busy}>{busy ? 'Looking up…' : 'Look up domain'}</button>
      </form>
      {result && !result.ok && <p className="ig-error" role="alert">{result.error}</p>}
      {result && result.ok && (
        <>
          {result.registration && !result.registration.registered && <p className="posts-note">Not registered.</p>}
          {result.registration?.registered && (
            <p className="posts-note" role="status">
              Registrar: {result.registration.registrar || 'unknown'}.
              {result.registration.events.registration && ` Registered ${result.registration.events.registration.slice(0, 10)}.`}
              {result.registration.events.expiration && ` Expires ${result.registration.events.expiration.slice(0, 10)}.`}
              {result.registration.nameservers.length > 0 && ` Name servers: ${result.registration.nameservers.join(', ')}.`}
            </p>
          )}
          {Object.entries(result.dns).map(([kind, values]) => (
            <p key={kind} className="posts-note">{kind}: {values.join(' · ')}</p>
          ))}
          {result.subdomains.length > 0 && (
            <>
              <p className="posts-note">{result.subdomains.length} names seen in certificates:</p>
              <ul style={{ columns: 3, listStyle: 'none', padding: 0 }}>
                {result.subdomains.map((s) => <li key={s}>{s}</li>)}
              </ul>
            </>
          )}
          {Object.keys(result.errors).length > 0 && (
            <p className="posts-note">Some sources did not answer: {Object.keys(result.errors).join(', ')}.</p>
          )}
        </>
      )}
    </section>
  );
}

export default DomainLookup;
