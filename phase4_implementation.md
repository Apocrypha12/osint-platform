# Phase 4 Complete Implementation

All six inference features, organized by function and deployment.

## Architecture

All features are **read-only** over existing data (no new scraping, no schema changes).
Only `scan_variants` is expensive (keep behind a button, not scheduler).

## File Organization

```
analysis/
  network.py       # Shared followers, top interactors
  timezone.py      # UTC offset inference
  signals.py       # Re-follows, going-dark detection

identity/
  variants.py      # Username variant generation
  resolver.py      # (add) scan_variants integration with Aliens_eye

ui/
  network.py       # SharedFollowersPanel widget
```

## Feature Matrix

| Feature | File | Trigger | Cost | UI |
|---------|------|---------|------|-----|
| Shared followers | analysis/network.py | On-demand panel | Free | SharedFollowersPanel |
| Top interactors | analysis/network.py | On-demand | Free | List widget |
| Timezone | analysis/timezone.py | On-demand / report | Free | Badge on profile |
| Username variants | identity/variants.py | On-demand | Free | List |
| Scan variants | identity/resolver.py | On-demand button | **Expensive** | Status |
| Re-follow | analysis/signals.py | On-demand / report | Free | List |
| Going-dark | analysis/signals.py | On-demand / report | Free | Timeline overlay |

## Implementation Sequence

1. **analysis/network.py** — Shared followers + top interactors queries
2. **ui/network.py** — SharedFollowersPanel widget
3. **analysis/timezone.py** — Timezone inference
4. **analysis/signals.py** — Re-follow + going-dark detection
5. **identity/variants.py** — Username variant generation
6. **identity/resolver.py** — Aliens_eye integration (on-demand)

## On-Demand vs Scheduled

- **Scheduled**: None (all analysis is read-only)
- **On-demand**: Shared followers, interactors, timezone, re-follows, going-dark
- **Behind a button**: `scan_variants` (expensive, 10× API calls)

## UI Integration Points

### Timeline
- Overlay: posting silence + follower drop coincidence
- Badges: timezone inference result
- Events: re-follow markers

### Profile Panel
- Timezone badge (UTC+X or "Unknown")
- "Find shared followers" button (opens SharedFollowersPanel)
- "Check for re-follows" link
- "Going dark?" indicator (days_since_last_post > 30)

### Report Export
- Include: re-follows, going-dark signal, inferred timezone
- Link to shared followers (list usernames)

## Performance Notes

- **Shared followers**: O(|followers_a| + |followers_b|), typically <100ms
- **Top interactors**: O(|comments|), typically <50ms
- **Timezone**: O(|posts|), typically <20ms
- **Re-follows**: O(|follow_events|), typically <10ms
- **Going-dark**: O(1) on max() query, typically <5ms
- **Username variants**: O(1), instant
- **Scan variants**: O(10 × |sites|) ≈ 80k API calls, minutes

## Testing Scenarios

1. **Shared followers**: Two similar-named accounts → should show common followers
2. **Timezone**: Target with clear sleep window → should infer correct offset
3. **Re-follows**: Account that unfollowed then followed back → should appear in list
4. **Going-dark**: Account silent >30 days with follower drop → should flag it
5. **Variants**: Common username → should generate 8-10 plausible variants
6. **Scan variants**: Run on one variant set → should find cross-platform matches
