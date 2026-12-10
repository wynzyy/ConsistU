-- Migrasi 1: menambah kolom schedule_since pada tabel habits.
-- schedule_since = tanggal jadwal yang sekarang berlaku mulai dihitung.
-- Seluruh skrip berjalan sebagai SATU transaksi: gagal -> batal semua.
BEGIN;
ALTER TABLE habits ADD COLUMN schedule_since TEXT;
UPDATE habits SET schedule_since = start_date WHERE schedule_since IS NULL;
PRAGMA user_version = 1;
COMMIT;