import { useEffect, useState } from 'react';


export default function Cases() {
  const [cases, setCases] = useState([]);
  const [selected, setSelected] = useState(null);
  const [allTargets, setAllTargets] = useState([]);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [pick, setPick] = useState('');
  const [message, setMessage] = useState(null);
  const [error, setError] = useState(null);

  const loadCases = async () => setCases(await window.api.cases.list());
  const loadDetail = async (id) => setSelected(await window.api.cases.detail(id));

  useEffect(() => {
    loadCases();
    window.api.cases.targets().then(setAllTargets);
  }, []);

  const run = async (action) => {
    setError(null);
    setMessage(null);
    try {
      await action();
    } catch (e) {
      setError(e.message.replace(/^Error invoking remote method '[^']+': (Error: )?/, ''));
    }
  };

  const create = () => run(async () => {
    const result = await window.api.cases.create({ name, description });
    setName('');
    setDescription('');
    await loadCases();
    await loadDetail(result.id);
  });

  const addTarget = () => run(async () => {
    if (!pick) return;
    await window.api.cases.addTarget(selected.case.id, Number(pick));
    setPick('');
    await loadDetail(selected.case.id);
    await loadCases();
  });

  const removeTarget = (targetId) => run(async () => {
    await window.api.cases.removeTarget(selected.case.id, targetId);
    await loadDetail(selected.case.id);
    await loadCases();
  });

  const exportZip = () => run(async () => {
    const path = await window.api.cases.exportZip(selected.case.id);
    setMessage(`Saved to ${path}`);
  });

  const inCase = new Set((selected?.targets || []).map((t) => t.id));
  const addable = allTargets.filter((t) => !inCase.has(t.id));

  return (
    <div className="ig cases">
      <h2 className="page-title">Cases</h2>
      {error && <p className="ig-error" role="alert">{error}</p>}
      {message && <p style={{ color: 'var(--success)' }} role="status">{message}</p>}

      <div className="panel">
        <h3>New case</h3>
        <div className="ig-add">
        <input aria-label="Case name" placeholder="Case name" value={name} onChange={(e) => setName(e.target.value)} />
        <input className="grow" aria-label="Description" placeholder="Description (optional)" value={description}
          onChange={(e) => setDescription(e.target.value)} />
        <button className="ig-btn primary" onClick={create} disabled={!name.trim()}>Create case</button>
        </div>
      </div>

      <div style={{ display: 'flex', gap: '16px', alignItems: 'flex-start' }}>
        <div className="panel" style={{ flex: 1 }}>
          <h3>All cases</h3>
          {cases.length === 0 && <p style={{ color: 'var(--text-tertiary)' }}>No cases yet.</p>}
          <ul style={{ listStyle: 'none' }}>
            {cases.map((c) => (
              <li key={c.id} style={{ marginBottom: '6px' }}>
                <button
                  onClick={() => run(() => loadDetail(c.id))}
                  className={`ig-btn ${selected?.case.id === c.id ? 'primary' : ''}`}
                >
                  {c.name}
                </button>
                <span className="ig-muted"> {c.target_count} target(s)</span>
              </li>
            ))}
          </ul>
        </div>

        {selected && (
          <div className="panel" style={{ flex: 2 }}>
            <h3>{selected.case.name}</h3>
            {selected.case.description && <p style={{ color: 'var(--text-secondary)' }}>{selected.case.description}</p>}

            <div style={{ margin: '12px 0' }}>
              <select aria-label="Target to add" value={pick} onChange={(e) => setPick(e.target.value)}>
                <option value="">Add a target…</option>
                {addable.map((t) => (
                  <option key={t.id} value={t.id}>{t.platform}: {t.username}</option>
                ))}
              </select>{' '}
              <button className="ig-btn" onClick={addTarget} disabled={!pick}>Add to case</button>
            </div>

            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead>
                <tr style={{ backgroundColor: 'var(--bg-tertiary)', textAlign: 'left' }}>
                  <th style={{ padding: '6px' }}>Username</th>
                  <th style={{ padding: '6px' }}>Status</th>
                  <th style={{ padding: '6px' }}></th>
                </tr>
              </thead>
              <tbody>
                {selected.targets.map((t) => (
                  <tr key={t.id} style={{ borderTop: '1px solid var(--border)' }}>
                    <td style={{ padding: '6px' }}>{t.platform}: {t.username}</td>
                    <td style={{ padding: '6px' }}>{t.status || 'active'}</td>
                    <td style={{ padding: '6px' }}>
                      <button className="ig-btn" onClick={() => removeTarget(t.id)}>Remove</button>
                    </td>
                  </tr>
                ))}
                {selected.targets.length === 0 && (
                  <tr><td colSpan={3} style={{ padding: '12px', color: 'var(--text-tertiary)' }}>No targets in this case yet.</td></tr>
                )}
              </tbody>
            </table>

            <div style={{ marginTop: '12px' }}>
              <button className="ig-btn" onClick={exportZip}>Export zip</button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
