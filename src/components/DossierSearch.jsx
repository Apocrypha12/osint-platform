import React, { useState } from 'react';
import EvidenceList from './EvidenceList';

// Checks a username against about fifty sites with Maigret's database. Each hit is a lead, not proof it is the same person.
function DossierSearch({ username }) {
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);

  const search = async () => {
    setBusy(true);
    setResult(null);
    try {
      setResult(await window.api.dossier.search(username));
    } catch (error) {
      setResult({ ok: false, error: error.message });
    }
    setBusy(false);
  };

  return (
    <section style={{ margin: '16px 0' }}>
      <button className="ig-btn" disabled={busy} onClick={search}>
        {busy ? 'Checking with Maigret… (about 2 minutes)' : `Maigret check for "${username}"`}
      </button>
      {result && !result.ok && <p className="ig-error" role="alert">{result.error}</p>}
      {result && result.ok && (
        <>
          <p className="posts-note" role="status">
            Claimed on {result.found.length} of {result.sites_checked} sites checked. Leads only: the same name can belong to someone else.
          </p>
          <ul style={{ columns: 3, listStyle: 'none', padding: 0 }}>
            {result.found.map((f) => <li key={f.site}>{f.site}</li>)}
          </ul>
          <EvidenceList graph={result.graph} changes={result.changes} />
        </>
      )}
    </section>
  );
}

export default DossierSearch;
