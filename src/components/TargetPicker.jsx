import React from 'react';
import { Link } from 'react-router-dom';

function TargetPicker({ targets, targetId, onSelect, disabled }) {
  if (!targets) return <p className="text-muted">Loading accounts…</p>;
  if (!targets.length) return <p className="text-muted">No accounts yet. <Link to="/targets">Add one</Link>.</p>;
  return (
    <label className="feature-field">
      Account
      <select value={targetId ?? ''} disabled={disabled} onChange={(e) => onSelect(Number(e.target.value))}>
        {targets.map((t) => (
          <option key={t.id} value={t.id}>{t.username} ({t.platform})</option>
        ))}
      </select>
    </label>
  );
}

export default TargetPicker;
