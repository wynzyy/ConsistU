-- Migrasi 2: tabel riwayat poin (Tahap 4: Gamification).
-- Satu baris = satu perolehan poin. Poin kebiasaan terikat pada catatan penyelesaian
-- (log_id) dengan ON DELETE CASCADE: log/kebiasaan/akun dihapus -> poinnya ikut hilang,
-- sehingga poin selalu mencerminkan aktivitas yang benar-benar ada.
BEGIN;

CREATE TABLE IF NOT EXISTS user_points (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    points      INTEGER NOT NULL CHECK (points > 0),
    source_type TEXT NOT NULL CHECK (source_type IN ('habit', 'achievement', 'challenge')),
    log_id      INTEGER,
    ref_key     TEXT,
    description TEXT,
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (log_id)  REFERENCES habit_logs(id) ON DELETE CASCADE,
    -- poin kebiasaan wajib punya log_id; poin lencana/tantangan wajib punya ref_key
    CHECK ((source_type = 'habit' AND log_id IS NOT NULL)
        OR (source_type <> 'habit' AND ref_key IS NOT NULL))
);

-- Satu catatan penyelesaian hanya boleh menghasilkan poin SEKALI
CREATE UNIQUE INDEX IF NOT EXISTS idx_points_log
    ON user_points(log_id) WHERE log_id IS NOT NULL;
-- Satu lencana/tantangan hanya memberi poin SEKALI per pengguna
CREATE UNIQUE INDEX IF NOT EXISTS idx_points_ref
    ON user_points(user_id, source_type, ref_key) WHERE ref_key IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_points_user ON user_points(user_id);

-- Catatan penyelesaian yang SUDAH ADA sebelum migrasi ini diberi 10 poin
INSERT INTO user_points (user_id, points, source_type, log_id, description)
SELECT user_id, 10, 'habit', id, 'Menyelesaikan kebiasaan' FROM habit_logs;

PRAGMA user_version = 2;
COMMIT;