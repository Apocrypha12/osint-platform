"""Complete database schema for piilocal v0.1.2 with family graph."""

SCHEMA_V0_1_0 = """
CREATE TABLE IF NOT EXISTS broker(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, domain TEXT,
  search_url TEXT, optout_url TEXT, source TEXT,
  UNIQUE(name, domain));
CREATE TABLE IF NOT EXISTS listing(
  id INTEGER PRIMARY KEY,
  broker_id INTEGER NOT NULL REFERENCES broker(id) ON DELETE CASCADE,
  identity_id INTEGER,
  status TEXT NOT NULL DEFAULT 'unknown',
  score INTEGER NOT NULL DEFAULT 0,
  evidence TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL,
  UNIQUE(broker_id, identity_id));
CREATE TABLE IF NOT EXISTS recheck_log(
  id INTEGER PRIMARY KEY, at TEXT NOT NULL, broker_id INTEGER,
  status TEXT, score INTEGER, note TEXT);
CREATE INDEX IF NOT EXISTS idx_listing_status ON listing(status);
"""

SCHEMA_V0_1_2_FAMILY = """
CREATE TABLE IF NOT EXISTS family_person(
  id INTEGER PRIMARY KEY,
  identity_id INTEGER UNIQUE,
  name TEXT NOT NULL,
  known_aliases TEXT,
  phone TEXT,
  email TEXT,
  address TEXT,
  metadata TEXT,
  first_seen TEXT,
  last_updated TEXT);

CREATE TABLE IF NOT EXISTS family_edge(
  id INTEGER PRIMARY KEY,
  person_id INTEGER NOT NULL REFERENCES family_person(id),
  related_person_id INTEGER REFERENCES family_person(id),
  relationship_type TEXT,
  confidence INTEGER,
  source TEXT,
  evidence TEXT,
  first_seen TEXT,
  last_seen TEXT,
  UNIQUE(person_id, related_person_id, relationship_type));

CREATE TABLE IF NOT EXISTS family_event(
  id INTEGER PRIMARY KEY,
  person_id INTEGER REFERENCES family_person(id),
  event_type TEXT,
  details TEXT,
  timestamp TEXT,
  source_module TEXT);

CREATE TABLE IF NOT EXISTS intelligence_report(
  id INTEGER PRIMARY KEY,
  subject_id INTEGER REFERENCES family_person(id),
  report_type TEXT,
  data_json TEXT,
  created_at TEXT,
  exported_at TEXT);

CREATE INDEX IF NOT EXISTS idx_family_person_name ON family_person(name);
CREATE INDEX IF NOT EXISTS idx_family_person_phone ON family_person(phone);
CREATE INDEX IF NOT EXISTS idx_family_person_email ON family_person(email);
CREATE INDEX IF NOT EXISTS idx_family_edge_person ON family_edge(person_id);
CREATE INDEX IF NOT EXISTS idx_family_edge_related ON family_edge(related_person_id);
CREATE INDEX IF NOT EXISTS idx_family_event_person ON family_event(person_id);
"""

SCHEMA_CREDIT = """
CREATE TABLE IF NOT EXISTS reading(
  id INTEGER PRIMARY KEY, at TEXT NOT NULL, score INTEGER NOT NULL,
  model TEXT NOT NULL, bureau TEXT NOT NULL, source TEXT,
  note TEXT, UNIQUE(at, model, bureau));
"""

def get_full_schema():
    """Return all schema statements combined."""
    return SCHEMA_V0_1_0 + SCHEMA_V0_1_2_FAMILY + SCHEMA_CREDIT
