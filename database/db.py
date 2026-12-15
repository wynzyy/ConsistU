import os
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR/ "data"
DB_PATH = Path(os.environ.get("CONSISTU_DB") or DATA_DIR / "consistu.db")
SCHEMA_PATH = Path(__file__).resolve().parent/"schema.sql"
MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"

def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def run_migrations(conn):
    versi_sekarang = conn.execute("PRAGMA user_version").fetchone()[0]
    for path in sorted(MIGRATIONS_DIR.glob("[0-9][0-9][0-9]_*.sql")):
        nomor = int(path.name[:3])
        if nomor > versi_sekarang:
            conn.executescript(path.read_text(encoding="utf-8"))

def initialize_database():
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn = get_connection()
    try:
        conn.executescript(schema_sql)   # tabel dasar (aman dijalankan ulang)
        run_migrations(conn)             # perubahan struktur yang belum diterapkan
        conn.commit()
    finally:
        conn.close()

if __name__ == "__main__" :
    initialize_database()
    conn = get_connection()
    try:
        tabel = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
        print("Tabel yang ada:", [row["name"] for row in tabel])
        fk = conn.execute("PRAGMA foreign_keys").fetchone()[0]
        print("Foreign key aktif:", fk)
    finally:
        conn.close()
