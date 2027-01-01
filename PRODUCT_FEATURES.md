# Product Features

Five features that turn the scraper from a data collector into a deliverable product.

## 1. Report Generation

Generate standalone HTML reports — hand to clients, lawyers, or archive.

**Includes:**
- Profile info (platform, username, bio)
- Profile changes (field diffs with timestamps)
- Follower events (100 most recent follows/unfollows)
- Timeline (200 most recent events across all post types)
- Self-contained styling (no external CSS)
- Evidence chain status (valid/broken)

**Usage:**

```python
from report_export import export_report

path = export_report(Path("osint.db"), target_id=42)
# → reports/instagram_username.html
```

**Result:** Browser-ready HTML file, no dependencies, no server needed.

---

## 2. Case Management

Group targets into investigations with shared notes.

**Tables:**
- `cases` — named investigations
- `case_targets` — targets in each case
- `case_notes` — investigation notes (linked to targets or standalone)

**Usage:**

```python
from product_features import CaseManager

manager = CaseManager(Path("osint.db"))

# Create investigation
case_id = manager.create_case("Suspicious Network", "Coordinated inauthentic behavior")

# Add targets
manager.add_target(case_id, target_id_1)
manager.add_target(case_id, target_id_2)

# Add notes
manager.add_note(case_id, "All accounts created within 2 days", target_id=target_id_1)
manager.add_note(case_id, "Shared profile photo (avatar cluster 42)")

# Case timeline (all events from all targets, merged)
events = manager.case_timeline(case_id, limit=500)
```

**Result:** One timeline view for the entire investigation.

---

## 3. Alert Rules

Conditional webhooks — only fire when it matters.

**Types:**
- `follower_drop` — threshold (e.g., 10% loss)
- `new_post` — any new post
- `bio_change` — profile edited
- `going_dark` — no posts for N days (configurable)
- `post_deleted` — post removed

**Usage:**

```python
from product_features import AlertRuleEngine

engine = AlertRuleEngine(Path("osint.db"))

# Create rule: notify only on 15%+ follower drop
conn.execute(
    "INSERT INTO alert_rules (target_id, kind, threshold, webhook_url, enabled) "
    "VALUES (?, 'follower_drop', 0.15, ?, 1)",
    (target_id, "https://hooks.slack.com/services/..."),
)

# Check if event fires rules
event = {"kind": "follower_drop", "pct_drop": 0.20}
fired = engine.check_rules(target_id, event)
if fired:
    for rule in fired:
        httpx.post(rule["webhook_url"], json={"event": event, "rule": rule})
```

**Result:** Noise-free alerts tied to actual changes.

---

## 4. Cross-Platform Person Timeline

Unified view of one person across linked accounts (same-person dedup).

**Usage:**

```python
from product_features import person_timeline

# Instagram account + linked Twitter + linked TikTok = one timeline
events = person_timeline(Path("osint.db"), target_id=42, limit=500)
# Returns: merged, sorted by timestamp, deduped
```

**What it does:**
1. Query `identity_links` to find all accounts linked to target
2. Resolve linked (platform, user_id) back to target_ids
3. Fetch timeline for each target
4. Merge and sort by timestamp
5. Return as one stream

**Result:** "This is one person" view across all platforms.

---

## 5. Media Dedup

Find media files that appear on multiple targets (identical SHA256).

**SQL query:**
```sql
SELECT sha256, COUNT(*) AS n, GROUP_CONCAT(...) AS targets
FROM media m
JOIN posts p ON p.id = m.post_id
JOIN targets t ON t.id = p.target_id
WHERE sha256 IS NOT NULL
GROUP BY sha256
HAVING n > 1
ORDER BY n DESC
```

**Usage:**

```python
from product_features import find_duplicate_media

dupes = find_duplicate_media(Path("osint.db"))
# Returns: [
#   {"sha256": "abc123", "count": 3, "targets": ["instagram:alice", "twitter:bob", "tiktok:charlie"]},
#   ...
# ]
```

**Result:** Exact identity links (no fuzzy matching, no threshold).

---

## Build Order

| # | Feature | Build time | Signal value | Payoff |
|---|---------|-----------|--------------|--------|
| 1 | Report | 30min | High | Deliverable artifact |
| 2 | Cases | 45min | High | Investigation grouping |
| 3 | Alerts | 30min | High | Noise-free webhooks |
| 4 | Person timeline | 20min | Very high | Cross-platform dedup |
| 5 | Media dedup | 10min | High | Exact identity links |

---

## File Summary

| Component | File |
|-----------|------|
| Schema | `product_features.sql` |
| Implementation | `product_features.py` |
| Report | `report_export.py` |
| Documentation | `PRODUCT_FEATURES.md` |

---

## Integration Checklist

- [ ] Run `product_features.sql` to create tables
- [ ] Import `product_features` module
- [ ] Add report export to UI (button → download HTML)
- [ ] Add case management panel to UI
- [ ] Add alert rule builder to UI
- [ ] Link person timeline to identity_links UI
- [ ] Show media dedup in analysis tab

---

## Examples

### Export a report

```python
from report_export import export_report

# Generate and save
path = export_report(db_path, target_id=42)
print(f"Report saved: {path}")
```

### Investigate a network

```python
from product_features import CaseManager

mgr = CaseManager(db_path)
case = mgr.create_case("Possible botnet", "Similar posting patterns")
for tid in suspicious_targets:
    mgr.add_target(case, tid)

# View case timeline
events = mgr.case_timeline(case)
for e in events[:20]:
    print(f"{e['detected_at']}: {e['platform']}:{e['username']} {e['event']}")
```

### Find exact copies

```python
from product_features import find_duplicate_media

dupes = find_duplicate_media(db_path)
for dupe in dupes[:10]:  # Top 10
    print(f"SHA256: {dupe['sha256']}")
    print(f"Found on: {', '.join(dupe['targets'])}")
```

### Set up smart alerts

```python
conn.execute(
    "INSERT INTO alert_rules (target_id, kind, threshold, webhook_url, enabled) "
    "VALUES (?, ?, ?, ?, 1)",
    (target_id, "follower_drop", 0.10, webhook_url),  # 10% drop
)
```
