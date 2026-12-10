-- Tabel autentikasi
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    salt          TEXT NOT NULL,
    iterations    INTEGER NOT NULL,
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Tabel profil (satu baris per pengguna)
CREATE TABLE IF NOT EXISTS user_profile (
    user_id      INTEGER PRIMARY KEY,
    display_name TEXT NOT NULL,
    status       TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Tabel pengaturan dan status onboarding
CREATE TABLE IF NOT EXISTS user_settings (
    user_id              INTEGER PRIMARY KEY,
    theme                TEXT NOT NULL DEFAULT 'light'
                         CHECK (theme IN ('light', 'dark')),
    onboarding_completed INTEGER NOT NULL DEFAULT 0
                         CHECK (onboarding_completed IN (0, 1)),
    daily_habit_target   INTEGER NOT NULL DEFAULT 3
                         CHECK (daily_habit_target >= 1),
    goal                 TEXT,
    time_preference      TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Habit Tracker
CREATE TABLE IF NOT EXISTS habits (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL,
    name          TEXT NOT NULL,
    description   TEXT,
    category      TEXT NOT NULL DEFAULT 'Other'
                  CHECK (category IN ('Education', 'Health', 'Productivity',
                                      'Personal Development', 'Lifestyle', 'Other')),
    schedule_type TEXT NOT NULL DEFAULT 'daily'
                  CHECK (schedule_type IN ('daily', 'specific_days',
                                           'weekly_target', 'custom')),
    schedule_days TEXT,
    weekly_target INTEGER CHECK (weekly_target IS NULL OR weekly_target BETWEEN 1 AND 7),
    interval_days INTEGER CHECK (interval_days IS NULL OR interval_days >= 2),
    start_date    TEXT NOT NULL,
    created_at    TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_habits_user ON habits(user_id);

-- Riwayat penyelesaian. UNIQUE mencegah catatan ganda (kebiasaan + tanggal sama).
CREATE TABLE IF NOT EXISTS habit_logs (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL,
    habit_id   INTEGER NOT NULL,
    log_date   TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (habit_id, log_date),
    FOREIGN KEY (user_id)  REFERENCES users(id)  ON DELETE CASCADE,
    FOREIGN KEY (habit_id) REFERENCES habits(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_habit_logs_user_date ON habit_logs(user_id, log_date);