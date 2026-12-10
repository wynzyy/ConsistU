-- Migrasi 4: Streak Challenge (Tahap 4C).
--   challenges       = satu baris untuk SETIAP percobaan tantangan (riwayat tersimpan)
--   challenge_habits = kebiasaan yang dipilih pada percobaan itu
--   challenge_logs   = hasil per hari yang sudah dievaluasi ('done' atau 'missed')
-- evaluated_until = tanggal terakhir yang hasilnya sudah FINAL. Hari ini belum final.
BEGIN;

CREATE TABLE IF NOT EXISTS challenges (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL,
    days            INTEGER NOT NULL CHECK (days IN (7, 30, 100)),
    status          TEXT NOT NULL DEFAULT 'active'
                    CHECK (status IN ('active', 'completed', 'failed')),
    start_date      TEXT NOT NULL,
    evaluated_until TEXT NOT NULL,
    end_date        TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    -- tantangan yang masih berjalan belum punya tanggal selesai, yang lain wajib punya
    CHECK ((status = 'active' AND end_date IS NULL)
        OR (status <> 'active' AND end_date IS NOT NULL)),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
-- Satu program hanya boleh punya SATU tantangan aktif per pengguna
CREATE UNIQUE INDEX IF NOT EXISTS idx_challenges_one_active
    ON challenges(user_id, days) WHERE status = 'active';
CREATE INDEX IF NOT EXISTS idx_challenges_user ON challenges(user_id);

CREATE TABLE IF NOT EXISTS challenge_habits (
    challenge_id INTEGER NOT NULL,
    user_id      INTEGER NOT NULL,
    habit_id     INTEGER NOT NULL,
    PRIMARY KEY (challenge_id, habit_id),
    FOREIGN KEY (challenge_id) REFERENCES challenges(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id)      REFERENCES users(id)      ON DELETE CASCADE,
    FOREIGN KEY (habit_id)     REFERENCES habits(id)     ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS challenge_logs (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL,
    challenge_id INTEGER NOT NULL,
    log_date     TEXT NOT NULL,
    status       TEXT NOT NULL CHECK (status IN ('done', 'missed')),
    UNIQUE (challenge_id, log_date),
    FOREIGN KEY (user_id)      REFERENCES users(id)      ON DELETE CASCADE,
    FOREIGN KEY (challenge_id) REFERENCES challenges(id) ON DELETE CASCADE
);

PRAGMA user_version = 4;
COMMIT;