# OSINT Platform v0.1.2 - Integration Architecture

**Purpose:** Design integration of 7 new intelligence modules into piilocal + platform  
**Status:** READY FOR IMPLEMENTATION (awaiting module files)

---

## 1. Module Structure

### Current Modules (4)
```
piilocal/
├── __init__.py          (package init + version)
├── http.py              (HTTP transport)
├── detect.py            (PII scoring)
├── brokers.py           (database + catalog)
└── recheck.py           (re-checking logic)
```

### New Modules (7) - Structure Pattern
```python
# Each new module follows this pattern:
piilocal/{module}.py
├── check(query, **kwargs) -> {status, data, evidence}
├── analyze(query, **kwargs) -> {results: [...]}
├── validate(query) -> bool
└── _transform(data) -> normalized_dict

# Tests:
selftest_{module}.py (with 4-6 tests per module)
```

---

## 2. Proposed Modules

### A. Phone Lookup (phone.py)

**API:**
```python
# Lookup a phone number
phone.check(number)
→ {
    'valid': bool,
    'type': 'mobile'|'landline'|'voip',
    'carrier': str,
    'region': str,
    'score': int,  # 0-100 confidence
    'evidence': [...]
}

# Validate format
phone.validate(number) → bool

# Full analysis
phone.analyze(number) → {
    'portability_status': str,
    'recent_changes': [...],
    'related_numbers': [...],
}
```

**Database Schema:**
```sql
CREATE TABLE IF NOT EXISTS phone_lookup(
  id INTEGER PRIMARY KEY,
  number TEXT UNIQUE NOT NULL,
  type TEXT,           -- mobile, landline, voip, unknown
  carrier TEXT,
  region TEXT,
  valid BOOLEAN,
  checked_at TEXT,
  cached_data TEXT      -- JSON blob
);
```

---

### B. DEA Licensing (dea.py)

**API:**
```python
# Check DEA number validity and registrant
dea.check(dea_number)
→ {
    'valid': bool,
    'registrant': str,
    'location': str,
    'type': 'individual'|'organization'|'unknown',
    'score': int,  # 0-100 confidence
}

# Validate format (DEA numbers have specific format: BB1234567)
dea.validate(dea_number) → bool

# Analyze DEA registrant
dea.analyze(dea_number) → {
    'registration_status': 'active'|'inactive'|'revoked',
    'history': [...],
}
```

**Database Schema:**
```sql
CREATE TABLE IF NOT EXISTS dea_lookup(
  id INTEGER PRIMARY KEY,
  dea_number TEXT UNIQUE NOT NULL,
  registrant TEXT,
  location TEXT,
  valid BOOLEAN,
  checked_at TEXT,
  cached_data TEXT
);
```

---

### C. Email Trace (emailtrace.py)

**API:**
```python
# Analyze email address
emailtrace.check(email)
→ {
    'valid': bool,
    'domain_valid': bool,
    'provider': str,
    'registrant': str,
    'associated_names': [...],
    'score': int,
}

# Validate email format
emailtrace.validate(email) → bool

# Full email analysis
emailtrace.analyze(email) → {
    'breach_history': [...],
    'related_accounts': [...],
    'domain_info': {...},
}
```

**Database Schema:**
```sql
CREATE TABLE IF NOT EXISTS email_trace(
  id INTEGER PRIMARY KEY,
  email TEXT UNIQUE NOT NULL,
  domain TEXT,
  provider TEXT,
  valid BOOLEAN,
  checked_at TEXT,
  cached_data TEXT
);
```

---

### D. Vehicle Recalls (recalls.py)

**API:**
```python
# Check vehicle recalls
recalls.check(vin)
→ {
    'valid_vin': bool,
    'make': str,
    'model': str,
    'year': int,
    'active_recalls': int,
    'evidence': [...]
}

# Validate VIN format
recalls.validate(vin) → bool

# Full recall analysis
recalls.analyze(vin) → {
    'recalls': [
        {'recall_id': str, 'description': str, 'severity': str, ...},
        ...
    ],
    'total': int,
    'severity_breakdown': {...}
}
```

**Database Schema:**
```sql
CREATE TABLE IF NOT EXISTS vehicle_data(
  id INTEGER PRIMARY KEY,
  vin TEXT UNIQUE NOT NULL,
  make TEXT,
  model TEXT,
  year INTEGER,
  checked_at TEXT,
  cached_data TEXT
);

CREATE TABLE IF NOT EXISTS vehicle_recalls(
  id INTEGER PRIMARY KEY,
  vin_id INTEGER REFERENCES vehicle_data(id),
  recall_id TEXT,
  description TEXT,
  severity TEXT,
  date_issued TEXT
);
```

---

### E. Name Aliasing (alias.py)

**API:**
```python
# Find name aliases/variations
alias.check(name)
→ {
    'primary': str,
    'variations': [...],
    'aliases': [...],
    'confidence': int,
}

# Validate name format
alias.validate(name) → bool

# Generate aliases
alias.analyze(name) → {
    'common_variations': [...],
    'phonetic_matches': [...],
    'initial_matches': [...],
}
```

**Database Schema:**
```sql
CREATE TABLE IF NOT EXISTS name_alias(
  id INTEGER PRIMARY KEY,
  primary_name TEXT NOT NULL,
  alias_name TEXT UNIQUE NOT NULL,
  type TEXT,  -- variation, nickname, initial, phonetic
  confidence INTEGER,
  UNIQUE(primary_name, alias_name)
);
```

---

### F. Court Records (courts.py)

**API:**
```python
# Search court records
courts.check(name, location=None)
→ {
    'records_found': int,
    'case_summary': str,
    'severity': str,
    'evidence': [...]
}

# Validate input
courts.validate(name) → bool

# Full court analysis
courts.analyze(name, location=None) → {
    'cases': [
        {'case_id': str, 'court': str, 'date': str, 'type': str, ...},
        ...
    ],
    'total': int,
    'case_types': {...}
}
```

**Database Schema:**
```sql
CREATE TABLE IF NOT EXISTS court_record(
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  case_id TEXT UNIQUE NOT NULL,
  court TEXT,
  case_type TEXT,
  date_filed TEXT,
  status TEXT,
  cached_data TEXT
);

CREATE INDEX idx_court_name ON court_record(name);
```

---

### G. Data Bundling (bundle.py)

**API:**
```python
# Bundle multiple intelligence modules
bundle.analyze(person_record)
→ {
    'person': {...},
    'phone': {...},      # phone.check() result
    'email': {...},      # emailtrace.check() result
    'dea': {...},        # dea.check() result
    'courts': {...},     # courts.check() result
    'vehicles': {...},   # recalls.analyze() result
    'aliases': [...],    # alias.analyze() result
    'family_graph': {...} # Connected relationships
}

# Export to multiple formats
bundle.export(data, format='json'|'csv'|'html'|'markdown')
→ bytes
```

**Database Schema:**
```sql
CREATE TABLE IF NOT EXISTS intelligence_bundle(
  id INTEGER PRIMARY KEY,
  subject_id INTEGER,      -- FK to person table
  created_at TEXT,
  exported_format TEXT,
  cached_result TEXT       -- JSON blob with all data
);
```

---

## 3. Family Graph Schema

### Core Tables

```sql
-- People/entities
CREATE TABLE IF NOT EXISTS family_person(
  id INTEGER PRIMARY KEY,
  identity_id INTEGER UNIQUE,  -- FK to existing identity
  name TEXT NOT NULL,
  known_aliases TEXT,           -- JSON array
  phone TEXT,
  email TEXT,
  address TEXT,
  metadata TEXT,                -- JSON blob
  first_seen TEXT,
  last_updated TEXT
);

-- Relationships/edges
CREATE TABLE IF NOT EXISTS family_edge(
  id INTEGER PRIMARY KEY,
  person_id INTEGER NOT NULL REFERENCES family_person(id),
  related_person_id INTEGER REFERENCES family_person(id),
  relationship_type TEXT,  -- spouse, parent, child, sibling, known_associate, etc
  confidence INTEGER,      -- 0-100
  source TEXT,            -- where did we find this relationship?
  evidence TEXT,
  first_seen TEXT,
  last_seen TEXT,
  UNIQUE(person_id, related_person_id, relationship_type)
);

-- Events/findings
CREATE TABLE IF NOT EXISTS family_event(
  id INTEGER PRIMARY KEY,
  person_id INTEGER REFERENCES family_person(id),
  event_type TEXT,      -- court_case, vehicle_registered, phone_associated, etc
  details TEXT,         -- JSON
  timestamp TEXT,
  source_module TEXT    -- which module found this?
);

-- Bundles of analysis
CREATE TABLE IF NOT EXISTS intelligence_report(
  id INTEGER PRIMARY KEY,
  subject_id INTEGER REFERENCES family_person(id),
  report_type TEXT,     -- comprehensive, investigation, etc
  data_json TEXT,       -- Full report as JSON
  created_at TEXT,
  exported_at TEXT
);

-- Create indexes for common queries
CREATE INDEX idx_family_person_name ON family_person(name);
CREATE INDEX idx_family_person_phone ON family_person(phone);
CREATE INDEX idx_family_person_email ON family_person(email);
CREATE INDEX idx_family_edge_person ON family_edge(person_id);
CREATE INDEX idx_family_edge_related ON family_edge(related_person_id);
CREATE INDEX idx_family_event_person ON family_event(person_id);
```

### Relationship Types
```
- spouse
- parent
- child
- sibling
- grandparent
- grandchild
- aunt
- uncle
- cousin
- known_associate
- co_defendant
- co_registered_owner
- same_address_resident
- same_phone
- same_email
```

---

## 4. IPC Handler Patterns

### Electron Main Process (electron/main.js)

**Handler Pattern:**
```javascript
// Each module gets IPC handlers
ipcMain.handle('phone-check', async (event, number) => {
  try {
    const result = await python.spawn('piilocal.phone', ['check', number]);
    return { success: true, data: result };
  } catch (error) {
    return { success: false, error: error.message };
  }
});

// Naming convention:
// - ipcMain.handle('{module}-{action}', ...)
// - Module: phone, dea, emailtrace, recalls, alias, courts, bundle
// - Action: check, analyze, validate, export
```

**All Handlers:**
```
phone:
  - phone-check(number) → phone data
  - phone-analyze(number) → detailed analysis
  - phone-validate(number) → true/false

dea:
  - dea-check(dea_number) → DEA data
  - dea-analyze(dea_number) → registration status
  - dea-validate(dea_number) → true/false

emailtrace:
  - emailtrace-check(email) → email data
  - emailtrace-analyze(email) → breach history
  - emailtrace-validate(email) → true/false

recalls:
  - recalls-check(vin) → vehicle data
  - recalls-analyze(vin) → recalls list
  - recalls-validate(vin) → true/false

alias:
  - alias-check(name) → aliases found
  - alias-analyze(name) → full analysis
  - alias-validate(name) → true/false

courts:
  - courts-check(name, location) → records found
  - courts-analyze(name, location) → cases list
  - courts-validate(name) → true/false

bundle:
  - bundle-analyze(person_data) → full intelligence report
  - bundle-export(data, format) → bytes (json|csv|html|markdown)

family:
  - family-graph(person_id) → graph visualization data
  - family-relationships(person_id) → related people
```

### React Preload API (src/preload.js)

```javascript
window.api = {
  phone: {
    check: (number) => ipcRenderer.invoke('phone-check', number),
    analyze: (number) => ipcRenderer.invoke('phone-analyze', number),
    validate: (number) => ipcRenderer.invoke('phone-validate', number),
  },
  dea: {
    check: (number) => ipcRenderer.invoke('dea-check', number),
    analyze: (number) => ipcRenderer.invoke('dea-analyze', number),
    validate: (number) => ipcRenderer.invoke('dea-validate', number),
  },
  // ... (similar for other modules)
  bundle: {
    analyze: (data) => ipcRenderer.invoke('bundle-analyze', data),
    export: (data, format) => ipcRenderer.invoke('bundle-export', data, format),
  },
};
```

---

## 5. React UI Components

### Intelligence Sidebar

**Location:** `src/pages/Intelligence.jsx` (new page)

**Structure:**
```jsx
<div className="intelligence-container">
  <h2>Intelligence Modules</h2>
  
  <section className="module-section">
    <h3>Phone Lookup</h3>
    <input type="tel" placeholder="Enter phone number" />
    <button onClick={handlePhoneCheck}>Check</button>
    <PhoneResult data={phoneData} />
  </section>
  
  <section className="module-section">
    <h3>DEA Verification</h3>
    <input type="text" placeholder="Enter DEA number (e.g., BB1234567)" />
    <button onClick={handleDEACheck}>Check</button>
    <DEAResult data={deaData} />
  </section>
  
  <section className="module-section">
    <h3>Email Trace</h3>
    <input type="email" placeholder="Enter email address" />
    <button onClick={handleEmailCheck}>Check</button>
    <EmailResult data={emailData} />
  </section>
  
  <section className="module-section">
    <h3>Vehicle Recalls</h3>
    <input type="text" placeholder="Enter VIN" />
    <button onClick={handleRecallsCheck}>Check</button>
    <RecallsResult data={recallsData} />
  </section>
  
  <section className="module-section">
    <h3>Comprehensive Report</h3>
    <BundleAnalyzer targetData={selectedTarget} />
    <ExportOptions formats={['JSON', 'CSV', 'HTML', 'Markdown']} />
  </section>
</div>
```

**Result Components:**
- `PhoneResult.jsx` - Display phone validation + carrier info
- `DEAResult.jsx` - Display DEA registration status
- `EmailResult.jsx` - Display email verification + breach history
- `RecallsResult.jsx` - Display vehicle recall list
- `AliasResult.jsx` - Display name variations
- `CourtsResult.jsx` - Display court case summary
- `FamilyGraphViewer.jsx` - Graph visualization
- `BundleExporter.jsx` - Export to multiple formats

---

## 6. CLI Structure

### Current CLI Pattern
```bash
python -m piilocal.cli brokers import catalog.csv
python -m piilocal.cli recheck 1 --limit 200
python -m piilocal.cli listings 1 --render
```

### New CLI Commands

```bash
# Phone lookup
piilocal phone analyze 773-555-0117
piilocal phone validate 773-555-0117

# DEA verification
piilocal dea check BB1234563
piilocal dea validate BB1234563

# Email trace
piilocal emailtrace check example@gmail.com
piilocal emailtrace analyze example@gmail.com

# Vehicle recalls
piilocal recalls check 1HGBH41JXMN109186
piilocal recalls analyze 1HGBH41JXMN109186

# Name aliasing
piilocal alias check "John Smith"
piilocal alias analyze "John Smith"

# Court records
piilocal courts search "John Smith" --location "Chicago, IL"
piilocal courts analyze "John Smith"

# Data bundling
piilocal bundle analyze --identity 1 --output json
piilocal bundle export --format csv --output report.csv

# Family graph
piilocal family graph --person 1
piilocal family relationships --person 1

# Comprehensive report
piilocal report generate --identity 1 --format html
piilocal report export --identity 1 --file report.html
```

### CLI Implementation File
```python
# piilocal/cli.py (new file)
import argparse
import sys
from . import phone, dea, emailtrace, recalls, alias, courts, bundle

def main():
    parser = argparse.ArgumentParser(description="PII Intelligence Tools")
    subparsers = parser.add_subparsers(dest='module')
    
    # Phone subcommand
    phone_parser = subparsers.add_parser('phone')
    phone_subparsers = phone_parser.add_subparsers(dest='action')
    phone_subparsers.add_parser('check').add_argument('number')
    phone_subparsers.add_parser('validate').add_argument('number')
    phone_subparsers.add_parser('analyze').add_argument('number')
    
    # ... (similar for other modules)
    
    args = parser.parse_args()
    
    if args.module == 'phone':
        if args.action == 'check':
            result = phone.check(args.number)
        elif args.action == 'analyze':
            result = phone.analyze(args.number)
        # ...
        print(json.dumps(result, indent=2))
```

---

## 7. Standalone Tool: piilocal-intel

### Package Structure
```
piilocal-intel/
├── setup.py
├── README.md
├── LICENSE
├── requirements.txt      (empty - no dependencies!)
├── piilocal_intel/
│   ├── __main__.py      (entry point)
│   ├── __init__.py
│   ├── cli.py           (main CLI handler)
│   ├── formatters.py    (JSON, CSV, HTML, Markdown export)
│   └── models.py        (Result models)
└── tests/
    └── test_cli.py
```

### setup.py Pattern
```python
from setuptools import setup

setup(
    name='piilocal-intel',
    version='0.1.0',
    description='Standalone intelligence tool for OSINT investigation',
    author='OSINT Platform',
    packages=['piilocal_intel'],
    entry_points={
        'console_scripts': [
            'piilocal-intel=piilocal_intel.__main__:main',
        ],
    },
    python_requires='>=3.6',
    install_requires=[],  # No external dependencies!
)
```

### Installation
```bash
# Install from local source
pip install ./piilocal-intel

# Or install directly
pip install piilocal-intel

# Usage
piilocal-intel phone analyze 773-555-0117
piilocal-intel phone analyze 773-555-0117 --format json > result.json
piilocal-intel phone analyze 773-555-0117 --format csv > result.csv
piilocal-intel phone analyze 773-555-0117 --format html > result.html
piilocal-intel phone analyze 773-555-0117 --format markdown > result.md
```

---

## 8. Export Formats

### JSON Format
```json
{
  "query": "773-555-0117",
  "module": "phone",
  "action": "analyze",
  "timestamp": "2027-01-02T12:34:56Z",
  "results": {
    "valid": true,
    "type": "mobile",
    "carrier": "Verizon",
    "region": "Illinois"
  }
}
```

### CSV Format
```csv
field,value
query,773-555-0117
module,phone
valid,true
type,mobile
carrier,Verizon
region,Illinois
```

### HTML Format
```html
<!DOCTYPE html>
<html>
<head>
  <title>Intelligence Report</title>
  <style>...</style>
</head>
<body>
  <h1>Phone Analysis Results</h1>
  <table>
    <tr><th>Field</th><th>Value</th></tr>
    <tr><td>Number</td><td>773-555-0117</td></tr>
    <tr><td>Valid</td><td>Yes</td></tr>
    <tr><td>Carrier</td><td>Verizon</td></tr>
  </table>
</body>
</html>
```

### Markdown Format
```markdown
# Phone Analysis Results

## Query
- **Number:** 773-555-0117

## Analysis
| Field | Value |
|-------|-------|
| Valid | Yes |
| Type | Mobile |
| Carrier | Verizon |
| Region | Illinois |
```

---

## 9. Database Migration

### Migration File: migrate_to_v0_1_2.py

```python
"""Auto-migration to v0.1.2 (adds family graph and intelligence modules)."""
import sqlite3

SCHEMA_V0_1_2 = """
-- ... (all family graph and module tables from section 3)
"""

def migrate(db_path='pii.sqlite3'):
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(SCHEMA_V0_1_2)
        conn.commit()
        print(f"✅ Migrated {db_path} to v0.1.2")
    except Exception as e:
        conn.rollback()
        print(f"❌ Migration failed: {e}")
        raise
    finally:
        conn.close()

if __name__ == '__main__':
    migrate()
```

### Auto-migration in db.py
```python
def init():
    """Initialize database with auto-migration."""
    with db() as c:
        c.executescript(SCHEMA_V0_1_0)  # Existing schema
        c.executescript(SCHEMA_V0_1_2)  # New tables
        c.execute("PRAGMA user_version = 2")  # Mark version
```

---

## 10. Testing Strategy

### Test Files Structure
```
selftest_brokers.py        (27 tests - existing, ✅ passing)
selftest_phone.py          (6 tests - new)
selftest_dea.py            (6 tests - new)
selftest_emailtrace.py     (6 tests - new)
selftest_recalls.py        (6 tests - new)
selftest_alias.py          (6 tests - new)
selftest_courts.py         (6 tests - new)
selftest_bundle.py         (8 tests - new)
selftest_family.py         (6 tests - new)
```

### Total: 72 tests (27 existing + 45 new)

### Test Running
```bash
# Run all tests
for f in selftest_*.py; do python $f; done

# Or via pytest (if available)
pytest -v selftest_*.py
```

---

## 11. Integration Checklist

### Phase 1: Module Integration (Once Files Provided)
- [ ] Add 7 new module files to piilocal/
- [ ] Add selftest_extra2.py with all module tests
- [ ] Verify all 72 tests pass (27 existing + 45 new)
- [ ] Add family graph schema
- [ ] Update piilocal/__init__.py version to 0.1.2

### Phase 2: IPC & Electron
- [ ] Add IPC handlers in electron/main.js
- [ ] Update preload.js with new API methods
- [ ] Test all handlers in Electron DevTools

### Phase 3: React UI
- [ ] Create Intelligence.jsx page
- [ ] Add result components (Phone, DEA, Email, etc.)
- [ ] Add family graph viewer
- [ ] Add bundle exporter
- [ ] Wire into navigation menu

### Phase 4: CLI
- [ ] Create piilocal/cli.py with all commands
- [ ] Test CLI locally
- [ ] Add CLI to piilocal/__main__.py

### Phase 5: Standalone Tool
- [ ] Create piilocal-intel/ package
- [ ] Add setup.py and packaging
- [ ] Test pip install locally
- [ ] Verify standalone CLI works

### Phase 6: Documentation & Testing
- [ ] Update README with new modules
- [ ] Update PII_BROKER_GUIDE.md
- [ ] Run full integration tests
- [ ] Test all export formats

### Phase 7: Commit & Release
- [ ] Commit all changes
- [ ] Tag v0.1.2
- [ ] Update GitHub release notes

---

## Next Steps

1. **Obtain new modules** - selftest_extra2.py + 7 module files
2. **Run comprehensive code review** - All 11 files (4 existing + 7 new)
3. **Verify 72 tests pass** - 27 existing + 45 new
4. **Follow integration checklist** - Phase 1-7
5. **Release v0.1.2** - All deliverables committed

**Estimated time (with modules):** 2-3 hours for full integration + testing
