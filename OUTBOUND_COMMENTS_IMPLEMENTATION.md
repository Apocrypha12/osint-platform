# Outbound Comments Implementation

Complete bidirectional engagement analysis for Instagram. Target can now see both who comments on their posts AND who they comment on.

## Files Created

### Core Implementation
- **adapter_instagram_outbound.py** — `get_following()` and `get_outbound_comments()` methods for Instagram adapter
- **capability_outbound.py** — `OUTBOUND_COMMENTS` capability flag (add to adapter.py)
- **tracker_poll_outbound.py** — `poll_outbound()` method for Tracker class (on-demand, not scheduled)
- **migration_comments_source.sql** — Adds `source` column to comments table (inbound/outbound)

### Analysis
- **analysis_bidirectional_engagement.py** — Two-directional engagement queries:
  - `engagement_both_directions()` — Engagement statistics
  - `mutual_engagers()` — Accounts that both comment on target and receive comments

### UI Integration (Optional)
- **ui_signals_outbound_button.py** — "Scan outbound comments" button for Signals tab

## How It Works

### Instagram Limitation
Instagram doesn't expose a "comments by user" endpoint, so we use a bounded sample:

1. Get target's following list (up to 20 accounts by default)
2. For each followed account, fetch recent posts (up to 5 by default)
3. For each post, fetch comments (up to 50 per post)
4. Filter for comments authored by target (match user_id)
5. Store with `source='outbound'` to distinguish from `source='inbound'`

### Cost Analysis
- `20 accounts × 5 posts/account × 50 comments/post = 5,000 comment records` fetched
- Typical result: handful of actual outbound comments found
- **Sample, not census** — only finds comments on recently-active followed accounts
- **Expensive** — don't put on scheduler, run on-demand only
- **Requires auth** — needs logged-in session (like `get_followers`)

## Integration Steps

### 1. Add to adapter.py
```python
class Capability(Flag):
    ...
    OUTBOUND_COMMENTS = auto()
```

### 2. Add to adapters/instagram.py
```python
def get_following(self, profile: Profile, limit: int | None = None) -> list[FollowerRecord]:
    # (from adapter_instagram_outbound.py)

def get_outbound_comments(self, username: str, *, max_accounts: int = 20, posts_per_account: int = 5) -> list[Comment]:
    # (from adapter_instagram_outbound.py)

capabilities = (... | Capability.OUTBOUND_COMMENTS)
```

### 3. Run migration
```sql
ALTER TABLE comments ADD COLUMN source TEXT NOT NULL DEFAULT 'inbound';
CREATE INDEX idx_comments_source ON comments(platform, source);
```

### 4. Add to tracker.py Tracker class
```python
def poll_outbound(self, *, max_accounts: int = 20) -> dict:
    # (from tracker_poll_outbound.py)
```

### 5. (Optional) Add button to Signals tab
```python
# (from ui_signals_outbound_button.py)
```

## Usage

### From CLI
```python
from tracker import Tracker

tracker = Tracker(db_path, "instagram", username)
result = tracker.poll_outbound(max_accounts=20)
# → {"outbound_comments": 42}
```

### From UI (if integrated)
- Signals tab → Select target → "Scan outbound comments" button
- Results shown in confirmation dialog
- Only enabled for Instagram (only platform with support)

## Analysis Queries

### Find mutual engagers (strongest signal)
```python
from analysis_bidirectional_engagement import mutual_engagers

engagers = mutual_engagers(db_path, target_id)
# Returns accounts that both:
#   1. Comment on target's posts (inbound)
#   2. Receive comments from target (outbound)
```

### Engagement statistics
```python
from analysis_bidirectional_engagement import engagement_both_directions

stats = engagement_both_directions(db_path, target_id)
# {
#     "inbound_unique_commenters": 150,
#     "outbound_accounts_engaged": 45,
#     "bidirectional": 12,
#     "inbound_only": 138,
#     "outbound_only": 33,
# }
```

### Direct SQL
```sql
-- Who target comments on
SELECT DISTINCT post_id, author_username FROM comments
WHERE author_id = ? AND source = 'outbound'
GROUP BY post_id ORDER BY COUNT(*) DESC;

-- Accounts that get both inbound and outbound engagement
SELECT author_id, COUNT(*) AS total_engagement
FROM comments
WHERE author_id IN (
    SELECT DISTINCT author_id FROM comments
    WHERE post_id IN (SELECT id FROM posts WHERE target_id = ?)
      AND source = 'inbound'
)
GROUP BY author_id ORDER BY total_engagement DESC;
```

## When to Use

✅ **Good signals:**
- Find coordinated accounts (same person, multiple accounts)
- Identify close relationships (mutual engagement)
- Spot astroturfing (one-way engagement only)
- Map influence network (who engages with whom)

❌ **Not useful for:**
- Comprehensive comment history (only samples first 20 followed accounts)
- Accounts outside target's following list
- Historical posts (only recent 5 per account)

## Alternative Path

If you have **HikerAPI** access, check whether it exposes a user-comments endpoint — if it does, replace this entire scan with a single paginated API call. (Not yet verified whether endpoint exists.)

## Status

✅ Outbound comments scanning implemented
✅ Bidirectional engagement analysis added
⏳ UI integration (optional, ready to wire in)
