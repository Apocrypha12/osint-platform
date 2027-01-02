# PII Data Broker Checker - piilocal Module

A privacy-focused tool to detect if your personal information is exposed by data brokers and track removal efforts.

## Overview

**piilocal** checks whether your personal data is listed on data broker websites. It:

1. **Imports** broker catalogs from public datasets
2. **Detects** your presence using corroborated matching (surname + zip/phone/address)
3. **Tracks** status changes and removal effectiveness
4. **Alerts** on new listings and reappearances after removal
5. **Schedules** weekly rechecks to monitor removal persistence

## Architecture

### Core Modules

| Module | Purpose |
|--------|---------|
| `http.py` | HTTP transport with retry logic and fake responses for testing |
| `brokers.py` | Broker catalog management, import, and status tracking |
| `detect.py` | Presence detection with corroboration scoring |
| `recheck.py` | Scheduled re-checking, alerts, and status diffing |

### Database Schema

```sql
broker         -- Broker catalog (name, domain, search_url, opt-out_url)
listing        -- Personal data listings (broker, identity, status, score)
recheck_log    -- Historical check results (audit trail)
```

## Usage

### 1. Import Broker Catalog

```bash
# Import all brokers from CSV
python -m piilocal.cli brokers import catalog.csv

# Import only brokers with searchable profiles
python -m piilocal.cli brokers import catalog.csv --fillable

# Limit imports for testing
python -m piilocal.cli brokers import catalog.csv --fillable --limit 50
```

**CSV Format:** Any CSV with these column aliases:
- name: `name`, `company`, `broker`, `company_name`, `site`
- domain: `domain`, `website`, `url`, `homepage`
- search_url: `search_url`, `page_url`, `search_fillable_url`
- optout_url: `optout_url`, `optOutUrl`, `opt_out_url`, `removal_url`
- fillable: `search_fillable`, `fillable`, `automatable`

**Recommended sources:**
- [FramePrivacy](https://github.com/frameprivacy/open-data): `opt-outs.csv` (has `search_fillable` and `page_url`)
- Other public opt-out datasets

### 2. List Available Brokers

```bash
python -m piilocal.cli brokers list | head -20
```

Output shows broker ID, name, and whether searchable.

### 3. Check Identity Against Brokers

```bash
# Dry run (prints URLs, no requests)
python -m piilocal.cli recheck 1 --dry-run --limit 5

# Real check (queries 200 brokers, ~4 minutes at 1 req/sec)
python -m piilocal.cli recheck 1 --limit 200

# Check all searchable brokers
python -m piilocal.cli recheck 1
```

The `identity` is a numeric ID in your identity database. Checks:
- Hit: surname + zip/phone/address → **LISTED**
- Possible: surname + name/city → **POSSIBLE**
- Miss: no surname → **CLEARED**
- Blocked: challenge page or rate-limited → **BLOCKED**

### 4. View Results

```bash
# Render as human-readable report
python -m piilocal.cli listings 1 --render

# Raw JSON for integration
python -m piilocal.cli listings 1
```

Output shows:
- Broker name and status (listed/possible/cleared/blocked)
- Confidence score
- Matched tokens (surname, zip, etc.)
- Opt-out URL if available

## Scoring Logic

### Match Algorithm

1. **Surname (3 points)** - Required for any match
2. **First name (+1)** - Corroborates surname
3. **Zip code (+3)** - Strong corroborator
4. **City (+2)** - Medium corroborator
5. **Phone last-4 (+2)** - Medium corroborator
6. **Street address (+2)** - Medium corroborator

### Status Classification

| Status | Score | Meaning |
|--------|-------|---------|
| LISTED | 5+ | High confidence: surname + strong corroborator |
| POSSIBLE | 3-4 | Medium confidence: surname + weak corroborator |
| CLEARED | 0-2 | No match or 404 |
| BLOCKED | - | Rate-limited or challenge page |
| UNKNOWN | - | No search URL for broker |

### Why No False Positives?

- **Corroboration required**: Surname alone (3 pts) doesn't trigger LISTED, only POSSIBLE
- **Common names**: Smith + Chicago might hit, but Smith + Chicago + zip is much more specific
- **No collisions**: Zip code and phone numbers are rare enough that false positives are unlikely

## Reappearance Detection

The tool tracks status transitions:

- `cleared → listed` = **REAPPEARED** (broker re-added your data, escalate to statutory request)
- `listed → cleared` = **CLEARED** (removal worked, verify permanence)
- `unknown → listed` = **NEW** (first discovery, file opt-out)
- `blocked` state is tracked but doesn't trigger removal alerts

## Scheduling

### Systemd Timer (Linux)

```ini
# /etc/systemd/system/piilocal-recheck.service
[Unit]
Description=PII Broker Re-check
After=network-online.target

[Service]
Type=oneshot
User=nobody
ExecStart=/usr/bin/python3 -m piilocal.cli recheck 1

# /etc/systemd/system/piilocal-recheck.timer
[Unit]
Description=Weekly PII Broker Re-check

[Timer]
OnCalendar=Mon 09:00
RandomizedDelaySec=1800
Persistent=true

[Install]
WantedBy=timers.target
```

Enable: `systemctl enable --now piilocal-recheck.timer`

### Windows Task Scheduler

```powershell
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday -At 9am
$action = New-ScheduledTaskAction -Execute "python" -Argument "-m piilocal.cli recheck 1"
Register-ScheduledTask -TaskName "PII Broker Recheck" -Trigger $trigger -Action $action
```

## Rate Limiting

- **Default: 1 request per second** (configurable)
- **200 brokers ≈ 4 minutes**
- Most rate limits kick in after ~100-200 requests/min, so 1 req/sec is safe
- Slower is safer (use `--rate 0.5` for 2 sec/request)

## Testing

All functionality is tested offline with fake HTTP responses:

```bash
python selftest_brokers.py
# 27 passed, 0 failed
```

Tests cover:
- Token extraction (name, zip, phone, address)
- URL parameter substitution
- HTML parsing and flattening
- Score calculation and classification
- HTTP error handling (403, 429, 404)
- Challenge page detection
- CSV import and deduplication
- Database operations (mark, listings, summary)
- Status diffing (new, reappeared, cleared)

## API Integration

### Mark Listing (Manual)

```python
from piilocal import brokers
brokers.init()
brokers.mark(broker_id=5, identity_id=123, status="cleared", score=0, evidence="opted out manually")
```

### Query Results

```python
from piilocal import brokers
brokers.init()
listings = brokers.listings(identity_id=123, status="listed")
for L in listings:
    print(f"{L['name']}: score {L['score']} - {L['optout_url']}")
```

### Summary

```python
from piilocal import brokers
summary = brokers.summary(identity_id=123)
print(f"Listed: {summary.get('listed', 0)}, Cleared: {summary.get('cleared', 0)}")
```

## Environment

```bash
# Set custom database path (default: pii.sqlite3)
export PII_DB=/path/to/pii.db
```

## Privacy Practices

- **Local-only**: All data stays in SQLite, no phone-home
- **No logging**: Checks are logged in database only
- **No aggregation**: Each identity is separate
- **Persistent**: Results kept for trend analysis
- **Revocable**: Delete `pii.db` to start fresh

## Troubleshooting

### Broker Not Found in Results

- Check: `brokers list | grep -i "broker name"`
- Import: `brokers import catalog.csv --fillable`
- Verify: Broker has `search_url` set

### Score Too High (False Positive)

- Confirm threshold: Smith + Chicago alone is `POSSIBLE` (3), not LISTED (5+)
- Check corroboration: Zip, phone, or address must match
- Common names: Increase threshold manually

### Rate Limiting (Many BLOCKED)

- Slow down: `--rate 0.5` instead of default 1.0
- Wait: Rate limits reset after ~1 hour
- Spread out: Check different identities on different days

### Challenge Page Not Detected

- Check: Broker may use new challenge format
- Report: Add marker to `BLOCK_MARKERS` in detect.py
- Workaround: Manually mark as `blocked`

## Future Work

- [ ] Proxy support for rate-limit evasion (ethical concerns)
- [ ] Automated opt-out integration (direct API calls)
- [ ] ML-based corroboration (fuzzy matching)
- [ ] API endpoint for integration
- [ ] Dashboard/reporting UI
- [ ] Multi-identity comparison
- [ ] CCPA/GDPR request automation

## License

MIT
