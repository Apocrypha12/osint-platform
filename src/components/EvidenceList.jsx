import React from 'react';

const label = (id) => id.slice(id.indexOf(':') + 1);

// Each link says what it is based on. "Observed" means the site said so; "possible" means a lead to check.
function EvidenceList({ graph = [], changes = [] }) {
  return (
    <section style={{ marginTop: 12 }}>
      {changes.map((c) => (
        <p key={c.provider} className="posts-note" role="status">
          {c.errored
            ? `${c.provider}: did not answer, so nothing was compared.`
            : c.first_check
              ? `${c.provider}: first check, ${c.added.length} link(s) recorded.`
              : `${c.provider}: ${c.added.length} new and ${c.not_seen.length} not seen since the last check.`}
        </p>
      ))}
      {graph.length > 0 && (
        <ul style={{ listStyle: 'none', padding: 0, fontSize: 13 }}>
          {graph.map((g) => (
            <li key={`${g.a}|${g.relation}|${g.b}|${g.provider}`}>
              {label(g.a)} <span className="ig-muted">{g.relation}</span> {label(g.b)}
              {' '}<span className="ig-muted">[{g.status}, {g.provider}]</span>
              {g.source && <span className="ig-muted"> · {g.source}</span>}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export default EvidenceList;
