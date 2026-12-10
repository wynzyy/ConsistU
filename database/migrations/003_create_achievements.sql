-- Migrasi 3: lencana (Tahap 4B: Achievement Badges).
-- 1) habit_logs.completed_at = jam LOKAL komputer saat kebiasaan dicentang
--    (dibutuhkan lencana Early Bird). Catatan lama bernilai NULL.
-- 2) achievements      = definisi lencana (sama untuk semua pengguna)
-- 3) user_achievements = lencana yang sudah diperoleh tiap pengguna + tanggalnya
BEGIN;

ALTER TABLE habit_logs ADD COLUMN completed_at TEXT;

CREATE TABLE IF NOT EXISTS achievements (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    code         TEXT NOT NULL UNIQUE,
    name         TEXT NOT NULL,
    description  TEXT NOT NULL,
    criteria     TEXT NOT NULL,
    kind         TEXT NOT NULL CHECK (kind IN ('habit', 'challenge')),
    target       INTEGER CHECK (target IS NULL OR target > 0),
    bonus_points INTEGER NOT NULL CHECK (bonus_points > 0),
    sort_order   INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS user_achievements (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id        INTEGER NOT NULL,
    achievement_id INTEGER NOT NULL,
    earned_at      TEXT NOT NULL,
    UNIQUE (user_id, achievement_id),
    FOREIGN KEY (user_id)        REFERENCES users(id)        ON DELETE CASCADE,
    FOREIGN KEY (achievement_id) REFERENCES achievements(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_user_achievements_user ON user_achievements(user_id);

INSERT OR IGNORE INTO achievements
    (code, name, description, criteria, kind, target, bonus_points, sort_order) VALUES
    ('getting_started', 'Getting Started', 'Langkah pertamamu menuju konsistensi.',
     'Selesaikan 7 Days Challenge.', 'challenge', NULL, 30, 1),
    ('first_week', 'First Week', 'Seminggu penuh bergerak.',
     'Menyelesaikan kebiasaan pada 7 hari berbeda.', 'habit', 7, 50, 2),
    ('early_bird', 'Early Bird', 'Memulai hari lebih awal.',
     'Menyelesaikan kebiasaan sebelum pukul 07.00 pada 5 hari berbeda.', 'habit', 5, 50, 3),
    ('goal_crusher', 'Goal Crusher', 'Target harianmu tercapai.',
     'Mencapai target kebiasaan harian pribadi pada 5 hari berbeda.', 'habit', 5, 75, 4),
    ('dedicated_learner', 'Dedicated Learner', 'Rajin belajar.',
     '20 penyelesaian pada kebiasaan berkategori Education.', 'habit', 20, 100, 5),
    ('consistency_builder', 'Consistency Builder', 'Konsistensi terbukti selama sebulan.',
     'Selesaikan 30 Days Challenge.', 'challenge', NULL, 150, 6),
    ('consistency_master', 'Consistency Master', 'Konsistensi tingkat tinggi.',
     'Selesaikan 100 Days Challenge.', 'challenge', NULL, 300, 7);

PRAGMA user_version = 3;
COMMIT;