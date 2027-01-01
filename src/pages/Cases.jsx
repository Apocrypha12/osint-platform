import { useEffect, useState } from 'react';

const box = { border: '1px solid #e5e7eb', borderRadius: '6px', padding: '12px', marginBottom: '16px' };
const button = { fontSize: '13px', padding: '4px 10px', marginRight: '6px' };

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
    <div>
      <h1 style={{ fontSize: '22px', fontWeight: 'bold', marginBottom: '12px' }}>Cases</h1>
      {error && <p style={{ color: 'red' }} role="alert">{error}</p>}
      {message && <p style={{ color: '#065f46' }} role="status">{message}</p>}

      <div style={box}>
        <h2 style={{ fontWeight: 'bold', marginBottom: '8px' }}>New case</h2>
        <input placeholder="Case name" value={name} onChange={(e) => setName(e.target.value)} />{' '}
        <input placeholder="Description (optional)" value={description}
          onChange={(e) => setDescription(e.target.value)} style={{ width: '320px' }} />{' '}
        <button style={button} onClick={create} disabled={!name.trim()}>Create case</button>
      </div>

      <div style={{ display: 'flex', gap: '16px', alignItems: 'flex-start' }}>
        <div style={{ ...box, flex: 1 }}>
          <h2 style={{ fontWeight: 'bold', marginBottom: '8px' }}>All cases</h2>
          {cases.length === 0 && <p style={{ color: '#9ca3af' }}>No cases yet.</p>}
          <ul>
            {cases.map((c) => (
              <li key={c.id} style={{ marginBottom: '6px' }}>
                <button
                  onClick={() => run(() => loadDetail(c.id))}
                  style={{ ...button, fontWeight: selected?.case.id === c.id ? 'bold' : 'normal' }}
                >
                  {c.name}
                </button>
                <span style={{ color: '#6b7280', fontSize: '12px' }}>{c.target_count} target(s)</span>
              </li>
            ))}
          </ul>
        </div>

        {selected && (
          <div style={{ ...box, flex: 2 }}>
            <h2 style={{ fontWeight: 'bold' }}>{selected.case.name}</h2>
            {selected.case.description && <p style={{ color: '#4b5563' }}>{selected.case.description}</p>}

            <div style={{ margin: '12px 0' }}>
              <select value={pick} onChange={(e) => setPick(e.target.value)}>
                <option value="">Add a target…</option>
                {addable.map((t) => (
                  <option key={t.id} value={t.id}>{t.platform}: {t.username}</option>
                ))}
              </select>{' '}
              <button style={button} onClick={addTarget} disabled={!pick}>Add to case</button>
            </div>

            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead>
                <tr style={{ backgroundColor: '#f9fafb', textAlign: 'left' }}>
                  <th style={{ padding: '6px' }}>Username</th>
                  <th style={{ padding: '6px' }}>Status</th>
                  <th style={{ padding: '6px' }}></th>
                </tr>
              </thead>
              <tbody>
                {selected.targets.map((t) => (
                  <tr key={t.id} style={{ borderTop: '1px solid #e5e7eb' }}>
                    <td style={{ padding: '6px' }}>{t.platform}: {t.username}</td>
                    <td style={{ padding: '6px' }}>{t.status || 'active'}</td>
                    <td style={{ padding: '6px' }}>
                      <button style={button} onClick={() => removeTarget(t.id)}>Remove</button>
                    </td>
                  </tr>
                ))}
                {selected.targets.length === 0 && (
                  <tr><td colSpan={3} style={{ padding: '12px', color: '#9ca3af' }}>No targets in this case yet.</td></tr>
                )}
              </tbody>
            </table>

            <div style={{ marginTop: '12px' }}>
              <button style={button} onClick={exportZip}>Export zip</button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
