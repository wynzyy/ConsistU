-- Migrasi 5: Daily Journal (Tahap 6).
-- Satu baris = satu entri jurnal milik satu pengguna. Akun dihapus -> jurnalnya ikut terhapus.
-- created_at / updated_at diisi dari Python dengan WAKTU LOKAL komputer
-- (format 'YYYY-MM-DD HH:MM:SS'), bukan UTC bawaan SQLite.
BEGIN;

CREATE TABLE IF NOT EXISTS journal_entries (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL,
    entry_date TEXT NOT NULL,                 -- tanggal penulisan, YYYY-MM-DD
    title      TEXT NOT NULL,
    content    TEXT,                          -- isi bebas (opsional)
    highlights TEXT,                          -- lima bagian refleksi, semuanya opsional
    thoughts   TEXT,
    reflection TEXT,
    gratitude  TEXT,
    lessons    TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CHECK (length(trim(title)) > 0 AND length(title) <= 80)
);

-- Mempercepat riwayat (terbaru di atas) dan pencarian per pengguna
CREATE INDEX IF NOT EXISTS idx_journal_user_date
    ON journal_entries(user_id, entry_date DESC, id DESC);

PRAGMA user_version = 5;
COMMIT;