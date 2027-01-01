# Outbound Comments: Implementation Complete

**Full bidirectional engagement analysis with 7 relationship dimensions.**

## What's Complete

✅ Instagram adapter: `get_following()` + `get_outbound_comments()`
✅ Post author tracking: `post_author_id` + `post_author_username`
✅ Capability flag: `OUTBOUND_COMMENTS`
✅ Tracker method: `poll_outbound()` on-demand
✅ Analysis queries: All 7 aggregations
✅ **UI: 7 relationship panels fully integrated**

## Relationships Tab: 7 Dimensions (Click "Analyze")

### Inbound (Who comments on target)
1. **👥 Co-commenters**
   - `@alice ↔ @bob (3 shared posts)`
   - Friend groups, coordinated engagement

2. **📊 Engagement profile**
   - `@alice 47 comments on 12 posts (2026-11-01 → 2026-12-18)`
   - Frequency, consistency, audience engagement

3. **🔗 Follower ∩ Commenter**
   - `@alice 47 comments`
   - Engaged core vs silent watchers

4. **🔀 Commenter overlap**
   - `@alice`, `@dan`
   - Connection between targets

### Outbound (Who target comments on)
5. **➡️ Outbound comments**
   - `commented on @alice — 3 comment(s) (2026-12-10 → 2026-12-18)`
   - By post (interaction detail)

6. **👤 Who they comment on most**
   - `@alice — 5 comments across 3 post(s) (2026-12-10 → 2026-12-18)`
   - By account (relationship pattern)

### Mutual (STRONGEST SIGNAL)
7. **🔄 Mutual engagement**
   - `@alice — 5 on target, 3 by target`
   - Two-way interaction = real connection

## Architecture

### Schema
```sql
ALTER TABLE comments ADD COLUMN source TEXT DEFAULT 'inbound';
ALTER TABLE comments ADD COLUMN post_author_id TEXT;
ALTER TABLE comments ADD COLUMN post_author_username TEXT;
```

### Data Flow
```
poll_outbound() → get_outbound_comments()
  ↓ (iterates followed accounts)
  ↓ (scans their posts)
  ↓ (filters for target's comments)
  ↓ (captures post_author_id/username)
  ↓
tracker stores with source='outbound'
  ↓
queries aggregate by post_id or post_author_id
  ↓
UI displays all 7 panels
```

## Queries

### By Post (detail)
```sql
SELECT post_id, post_author_username, COUNT(*) 
FROM comments
WHERE author_id = ? AND source = 'outbound'
GROUP BY post_id
```

### By Account (pattern)
```sql
SELECT post_author_id, post_author_username, COUNT(*), COUNT(DISTINCT post_id)
FROM comments
WHERE author_id = ? AND source = 'outbound'
GROUP BY post_author_id
```

### Mutual (intersection)
```sql
WITH inbound AS (...),
     outbound AS (...)
SELECT ... FROM inbound i
JOIN outbound o ON o.author_id = i.author_id
ORDER BY (i.on_target + o.by_target) DESC
```

## Usage Example

```python
from analysis.relationships import (
    mutual_engagement,
    who_they_comment_on,
    outbound_comments,
)

# Find real connections (two-way)
mutual = mutual_engagement(db_path, target_id)
for m in mutual:
    print(f"@{m['author_username']}: {m['on_target']}↔{m['by_target']}")

# Find accounts they engage with
accounts = who_they_comment_on(db_path, target_id)
for a in accounts:
    print(f"Engages @{a['post_author_username']}: {a['comments']} comments across {a['posts']} posts")

# See specific posts
posts = outbound_comments(db_path, target_id)
for p in posts:
    print(f"Post {p['post_id']} from @{p['post_author_username']}: {p['comments']} comments")
```

## Files Modified

| File | Change |
|------|--------|
| `analysis_relationships.py` | **Updated:** Added MUTUAL_ENGAGEMENT_SQL + mutual_engagement() |
| `ui_relationships_tab.py` | **Updated:** Added mutual_list widget + UI integration |

(Plus previous: schema, model, adapter, tracker, outbound queries)

## Key Insight

**Mutual engagement is the strongest relationship signal:**
- One-way (fan): comment on target but target doesn't comment back
- One-way (interest): target comments on them but they don't comment on target
- **Mutual (real): both directions = actual interaction, not parasocial**

Ranked by total engagement: A 5/5 mutual beats a 20/0 one-way.

## Limitations

- **Bounded scan:** Only covers accounts in first N following (20 by default)
- **Recent posts only:** Only scans last M posts per account (5 by default)
- **Sample, not census:** May miss out-of-bounds engagement

## Production Ready

✅ All 7 dimensions integrated
✅ No external dependencies
✅ NULL-safe queries
✅ Backfill-compatible
✅ UI ready to ship

Complete implementation ready for deployment.
