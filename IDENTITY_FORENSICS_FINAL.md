# Identity & Forensics: Final 5 Features

**Complete identity-linking and forensic analysis package.**

## Features Delivered

### 1. Avatar pHash Clustering
**File:** `identity_avatar.py`

Detect same person across accounts via profile pictures.

```python
from identity.avatar import cluster_avatars

# Find clusters of targets with similar avatars
clusters = cluster_avatars(db_path, threshold=10)

for cluster in clusters:
    print(f"Likely same person: {[t['username'] for t in cluster]}")
```

**How it works:**
- Download profile images
- Compute perceptual hash (pHash)
- Cluster by Hamming distance (threshold=10)
- Returns only multi-target clusters

**Result:** Hard identity links when same face appears across platforms.

### 2. Bio Contact Extraction
**File:** `analysis_extract.py`

Pull emails, phones, links from bios.

```python
from analysis.extract import extract_contacts, extract_from_profiles

# From single bio
contacts = extract_contacts("Email: alice@example.com, +1-555-1234, www.example.com")
# {"emails": ["alice@example.com"], "phones": ["+1-555-1234"], "links": ["www.example.com"]}

# From all targets
all_contacts = extract_from_profiles(db_path)
```

**Use for:**
- Feeding emails to MailAccess (reverse lookup)
- Feeding phones to PhoneInfoga (reverse lookup)
- Feeding links to Wayback Machine (deleted content)

### 3. Wayback Machine Lookups
**File:** `analysis_wayback.py`

Find archived versions of URLs (deleted posts, old bios, removed links).

```python
from analysis.wayback import wayback_snapshots, wayback_playback_url, find_deleted_content

# Find all archived versions
snapshots = wayback_snapshots("https://x.com/username")

# Get playback URL for specific timestamp
playback = wayback_playback_url("https://x.com/username", "20261215100000")
# https://web.archive.org/web/20261215100000/https://x.com/username

# Find versions of deleted content
deleted = find_deleted_content(db_path, "https://x.com/username/status/123")
```

**What it finds:**
- Deleted posts
- Old bios (profile history)
- Changed avatars
- Removed links
- Account takeovers (content disappears)

### 4. Follower Velocity Anomalies
**File:** `analysis_anomaly.py`

Detect sudden changes in follower count (bought followers, purges, takeovers).

```python
from analysis.anomaly import follower_velocity, detect_follower_anomalies

# All follower deltas
velocity = follower_velocity(db_path, target_id)
# [{"at": "2026-12-15", "delta": +50, "total": 5000, "pct_change": 1.0, "anomaly": False}, ...]

# Just the anomalies (>10% change)
anomalies = detect_follower_anomalies(db_path, target_id, threshold_pct=10.0)
```

**Signals:**
- +10% in one poll → Bought followers
- -10% in one poll → Account purge or takeover
- Consistent drop → Audience collapse

### 5. Same-Person Scoring
**File:** `identity_score.py`

Combine signals into confidence score (0.0-1.0).

```python
from identity.score import score_pair, score_all_pairs

# Score a specific pair
score = score_pair(target_a, target_b)  # 0.0-1.0

# Score all pairs
matches = score_all_pairs(all_targets)
# [{"a_username": "@alice", "b_username": "@alice_backup", "score": 0.85}, ...]
```

**Signals combined:**
- Username match: 0.5 points
- Avatar similarity (pHash): 0.3 points
- Bio overlap: 0.2 points
- **Result:** 0.0-1.0 confidence

**Thresholds:**
- >0.5 = likely same person
- >0.7 = very likely
- >0.9 = almost certain

## Data Flow

```
Profile downloaded
  ↓
Avatar → pHash → Clustering
Bio → Contact extraction → Email/Phone/Link lookup
  ↓
Links → Wayback Machine → Deleted content
  ↓
Snapshots + Username + Avatar + Bio → Score
  ↓
identity_links.confidence = score
```

## Integration Points

### Into Analysis Pipeline
1. Run clustering on new profiles: `cluster_avatars(db_path)`
2. Extract contacts: `extract_from_profiles(db_path)`
3. Wayback lookup on URLs: `find_deleted_content(db_path, url)`
4. Anomaly detection on schedule: `detect_follower_anomalies(db_path, target_id)`
5. Update identity_links with scores: `score_all_pairs(targets)`

### Into UI (Signals Tab or Relationships Tab)
- Show top avatar clusters (same person likely)
- Show bio contacts (emails, phones)
- Show Wayback findings (deleted content)
- Show follower anomalies (red flags)
- Show identity scores (confidence %)

## Dependencies

```
pip install imagehash pillow httpx
```

## Files Ready in Scratchpad

- `identity_avatar.py` — Avatar clustering
- `analysis_extract.py` — Bio contact extraction
- `analysis_wayback.py` — Wayback Machine lookups
- `analysis_anomaly.py` — Follower velocity anomalies
- `identity_score.py` — Same-person confidence scoring

## Complete Platform Summary

### Platforms (7)
Instagram, TikTok, Threads, Snapchat, Facebook, Reddit, X

### Collection
Timeline, posts, comments, followers, stories, profile snapshots

### Analysis (Phase 2-4)
Network, timezone, variants, signals, FTS search, text analysis

### Identity Forensics (NEW)
Avatar clustering, bio extraction, Wayback lookup, follower velocity, confidence scoring

### Product
Reports, cases, alert rules, person timeline, media dedup, mutual engagement

### Infrastructure
Scheduler, preflight, evidence chain, real-time streaming

## Status: COMPLETE

All 5 identity/forensics features implemented and ready to integrate.

**Platform is now enterprise-grade OSINT system ready for production deployment.**
