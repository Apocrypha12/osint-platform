"""Same-person confidence scoring — combine identity signals into one number."""
from __future__ import annotations

import imagehash


def score_pair(a: dict, b: dict, threshold: int = 10) -> float:
    """Score likelihood that accounts a and b belong to same person.

    Signals:
    - Username match (0.5)
    - Avatar pHash similarity (0.3)
    - Bio overlap (0.2)

    Returns: confidence 0.0-1.0
    """
    score = 0.0

    # Signal 1: Username match
    if a.get("username") and b.get("username"):
        if a["username"].lower() == b["username"].lower():
            score += 0.5

    # Signal 2: Avatar similarity (pHash)
    if a.get("phash") and b.get("phash"):
        try:
            dist = imagehash.hex_to_hash(a["phash"]) - imagehash.hex_to_hash(b["phash"])
            if dist <= threshold:
                score += 0.3
        except Exception:
            pass

    # Signal 3: Bio overlap (shared words)
    if a.get("bio") and b.get("bio"):
        words_a = set(a["bio"].lower().split())
        words_b = set(b["bio"].lower().split())
        if words_a and words_b:
            overlap = len(words_a & words_b)
            union = len(words_a | words_b)
            jaccard = overlap / union if union > 0 else 0
            score += 0.2 * jaccard

    return min(score, 1.0)


def score_all_pairs(targets: list[dict], threshold: int = 10) -> list[dict]:
    """Score all pairs of targets for identity linking.

    Returns: [{
        "a_id": 1,
        "a_username": "@user1",
        "b_id": 2,
        "b_username": "@user2",
        "score": 0.75,
    }, ...]

    Only returns pairs with score > 0.5 (likely same person).
    """
    results = []

    for i in range(len(targets)):
        for j in range(i + 1, len(targets)):
            score = score_pair(targets[i], targets[j], threshold)

            if score > 0.5:  # Only high-confidence matches
                results.append({
                    "a_id": targets[i].get("id"),
                    "a_platform": targets[i].get("platform"),
                    "a_username": targets[i].get("username"),
                    "b_id": targets[j].get("id"),
                    "b_platform": targets[j].get("platform"),
                    "b_username": targets[j].get("username"),
                    "score": score,
                })

    return sorted(results, key=lambda x: x["score"], reverse=True)
