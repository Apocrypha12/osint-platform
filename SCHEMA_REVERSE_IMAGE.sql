-- Reverse image search cache (75 credits per lookup — cache mandatory)

CREATE TABLE IF NOT EXISTS reverse_image_results (
    id          INTEGER PRIMARY KEY,
    target_id   INTEGER NOT NULL REFERENCES targets(id) ON DELETE CASCADE,
    image_url   TEXT    NOT NULL,
    result_json TEXT    NOT NULL,      -- Full Yandex CBIR result (JSON)
    fetched_at  TEXT    NOT NULL,
    UNIQUE (target_id, image_url)      -- Cache key: one result per (target, image)
);

-- Index for lookups
CREATE INDEX IF NOT EXISTS idx_reverse_image_target ON reverse_image_results(target_id);
CREATE INDEX IF NOT EXISTS idx_reverse_image_url ON reverse_image_results(image_url);

-- Cost: 75 ScrapingBee credits per unique (target_id, image_url) pair
-- Caching strategy: Same image on same target reuses result (UNIQUE constraint)
-- Result decay: Slow (image matches don't change often)
-- TTL: None (store indefinitely, results are stable)
