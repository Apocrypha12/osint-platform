-- Migration: Add interval_auto flag for dynamic recomputation
-- 1 = auto (recomputed each poll based on auth state)
-- 0 = user-pinned (interval stays fixed)

ALTER TABLE target_schedule ADD COLUMN interval_auto INTEGER NOT NULL DEFAULT 1;
