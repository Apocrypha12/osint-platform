import React from 'react';
import EmailLookup from '../components/EmailLookup';
import PhoneLookup from '../components/PhoneLookup';
import DomainLookup from '../components/DomainLookup';

const TOOLS = [
  ['Email', 'Sites where an address is registered, and its public Gravatar picture.', EmailLookup],
  ['Phone', 'Country, line type and time zone offline. WhatsApp details need a RapidAPI key.', PhoneLookup],
  ['Domain', 'Registration, DNS records and names seen in certificate logs.', DomainLookup],
];

function Lookups() {
  return (
    <div className="ig">
      <h2 className="page-title">Lookups</h2>
      {TOOLS.map(([title, note, Tool]) => (
        <div className="panel lookup" key={title}>
          <h3>{title}</h3>
          <p className="ig-muted">{note}</p>
          <Tool />
        </div>
      ))}
    </div>
  );
}

export default Lookups;
