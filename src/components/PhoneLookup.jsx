import React, { useState } from 'react';

const SECTIONS = [
  ['about', 'Status'],
  ['photo', 'Profile photo'],
  ['business', 'Business verification'],
  ['devices', 'Linked devices'],
  ['privacy', 'Privacy settings'],
  ['full', 'Full report'],
];

// Needs WHATSAPP_RAPIDAPI_KEY in .env. Results are leads; the number may belong to someone else.
function PhoneLookup() {
  const [phone, setPhone] = useState('');
  const [section, setSection] = useState('about');
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);

  const lookup = async (event) => {
    event.preventDefault();
    setBusy(true);
    setResult(null);
    try {
      setResult(await window.api.phones.lookup(phone.trim(), section));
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
          aria-label="Phone number"
          value={phone}
          onChange={(e) => setPhone(e.target.value)}
          placeholder="WhatsApp number with country code"
          required
        />
        <select aria-label="What to look up" value={section} onChange={(e) => setSection(e.target.value)}>
          {SECTIONS.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
        <button className="ig-btn" disabled={busy}>{busy ? 'Looking up…' : 'Look up number'}</button>
      </form>
      {result && !result.ok && <p className="ig-error" role="alert">{result.error}</p>}
      {result && result.ok && (
        <pre className="posts-note" style={{ whiteSpace: 'pre-wrap', maxHeight: 280, overflow: 'auto' }}>
          {typeof result.data === 'string' ? result.data : JSON.stringify(result.data, null, 2)}
        </pre>
      )}
    </section>
  );
}

export default PhoneLookup;
