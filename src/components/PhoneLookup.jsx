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
  const [offline, setOffline] = useState(null);

  const check = async () => {
    setOffline(null);
    try {
      setOffline(await window.api.phones.info(phone.trim()));
    } catch (error) {
      setOffline({ ok: false, error: error.message });
    }
  };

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
        <button className="ig-btn" type="button" onClick={check}>Check format (offline)</button>
      </form>
      {offline && !offline.ok && <p className="ig-error" role="alert">{offline.error}</p>}
      {offline && offline.ok && (
        <p className="posts-note" role="status">
          {offline.valid ? 'Valid' : 'Not valid'} {offline.type} number{offline.country ? ` in ${offline.country}` : ''}:
          {' '}{offline.international} ({offline.e164}){offline.time_zones.length > 0 && `, time zone ${offline.time_zones.join(', ')}`}.
        </p>
      )}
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
