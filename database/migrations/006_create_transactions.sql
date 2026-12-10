BEGIN;

CREATE TABLE IF NOT EXISTS transactions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    tx_type     TEXT NOT NULL CHECK (tx_type IN ('income', 'expense')),
    category    TEXT NOT NULL,
    amount      INTEGER NOT NULL CHECK (amount > 0 AND amount <= 10000000000),
    description TEXT,
    tx_date     TEXT NOT NULL,                -- tanggal transaksi, YYYY-MM-DD
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    -- Kategori harus sesuai jenis transaksi (pengaman kedua di luar validasi Python)
    CHECK (
        (tx_type = 'income'  AND category IN ('Uang Saku', 'Beasiswa', 'Gaji', 'Other Income'))
        OR
        (tx_type = 'expense' AND category IN ('Food', 'Transportation', 'Education',
                                              'Entertainment', 'Shopping', 'Other Expenses'))
    ),
    CHECK (description IS NULL OR length(description) <= 100)
);

CREATE INDEX IF NOT EXISTS idx_tx_user_date ON transactions(user_id, tx_date DESC, id DESC);
CREATE INDEX IF NOT EXISTS idx_tx_user_type_category ON transactions(user_id, tx_type, category);

PRAGMA user_version = 6;
COMMIT;