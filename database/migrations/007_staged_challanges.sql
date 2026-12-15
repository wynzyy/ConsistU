-- Migrasi 7: tantangan bertahap 7 -> 30 -> 100 hari.
BEGIN;

ALTER TABLE challenges ADD COLUMN carried_days INTEGER NOT NULL DEFAULT 0
    CHECK (carried_days >= 0);
ALTER TABLE challenges ADD COLUMN parent_id INTEGER
    REFERENCES challenges(id) ON DELETE SET NULL;

CREATE INDEX IF NOT EXISTS idx_challenges_parent ON challenges(parent_id);
PRAGMA user_version = 7;
COMMIT;
