import calendar
from datetime import date, datetime

from database.db import get_connection

SECTIONS = ("highlights", "thoughts", "reflection", "gratitude", "lessons")
SECTION_LABELS = {
    "highlights": "Highlights",
    "thoughts": "Thoughts",
    "reflection": "Reflection",
    "gratitude": "Gratitude",
    "lessons": "Lessons Learned",
}

MAX_TITLE = 80
MAX_FIELD = 5000
SEARCH_LIMIT = 100          # jumlah hasil maksimal yang ditampilkan
MAX_SEARCH_WORDS = 10       # kata pencarian yang dipakai
PREVIEW_LENGTH = 110

_TEXT_COLUMNS = ("title", "content") + SECTIONS


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _clean(value):
    value = (value or "").strip()
    return value or None


def _validate(title, content, sections, entry_date):
    title = (title or "").strip()
    if not title:
        raise ValueError("Judul wajib diisi.")
    if len(title) > MAX_TITLE:
        raise ValueError(f"Judul maksimal {MAX_TITLE} karakter.")

    sections = dict(sections or {})
    for key in sections:
        if key not in SECTIONS:
            raise ValueError("Bagian refleksi tidak dikenal.")

    content = _clean(content)
    rapi = {key: _clean(sections.get(key)) for key in SECTIONS}

    if content is not None and len(content) > MAX_FIELD:
        raise ValueError(f"Isi jurnal maksimal {MAX_FIELD} karakter.")
    for key, teks in rapi.items():
        if teks is not None and len(teks) > MAX_FIELD:
            raise ValueError(f"Bagian {SECTION_LABELS[key]} maksimal {MAX_FIELD} karakter.")
    if content is None and all(teks is None for teks in rapi.values()):
        raise ValueError("Tulis isi jurnal atau isi minimal satu bagian refleksi.")

    entry_date = (entry_date or date.today().isoformat()).strip()
    try:
        tanggal = date.fromisoformat(entry_date)
    except ValueError:
        raise ValueError("Format tanggal harus YYYY-MM-DD, contoh 2026-12-09.")
    if tanggal > date.today():
        raise ValueError("Tanggal jurnal tidak boleh tanggal yang belum tiba.")
    return title, content, rapi, entry_date


def _preview(row):
    sumber = row["content"] or next((row[k] for k in SECTIONS if row[k]), "")
    teks = " ".join(sumber.split())                   # rapikan baris baru & spasi ganda
    return teks if len(teks) <= PREVIEW_LENGTH else teks[:PREVIEW_LENGTH].rstrip() + "…"


def _to_dict(row):
    entry = dict(row)
    entry["filled"] = [key for key in SECTIONS if row[key]]   # bagian yang terisi
    entry["preview"] = _preview(row)
    return entry


# ---------- CRUD ----------
def add_entry(user_id, title, content="", sections=None, entry_date=None):
    title, content, rapi, entry_date = _validate(title, content, sections, entry_date)
    waktu = now_str()
    conn = get_connection()
    try:
        with conn:
            cursor = conn.execute(
                "INSERT INTO journal_entries (user_id, entry_date, title, content, "
                "highlights, thoughts, reflection, gratitude, lessons, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (user_id, entry_date, title, content,
                 *(rapi[k] for k in SECTIONS), waktu, waktu),
            )
            return cursor.lastrowid
    finally:
        conn.close()


def update_entry(user_id, entry_id, title, content="", sections=None, entry_date=None):
    title, content, rapi, entry_date = _validate(title, content, sections, entry_date)
    conn = get_connection()
    try:
        with conn:
            cursor = conn.execute(
                "UPDATE journal_entries SET entry_date = ?, title = ?, content = ?, "
                "highlights = ?, thoughts = ?, reflection = ?, gratitude = ?, lessons = ?, "
                "updated_at = ? WHERE id = ? AND user_id = ?",
                (entry_date, title, content, *(rapi[k] for k in SECTIONS),
                 now_str(), entry_id, user_id),
            )
            if cursor.rowcount == 0:
                raise ValueError("Jurnal tidak ditemukan.")
    finally:
        conn.close()


def delete_entry(user_id, entry_id):
    conn = get_connection()
    try:
        with conn:
            cursor = conn.execute(
                "DELETE FROM journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            )
            if cursor.rowcount == 0:
                raise ValueError("Jurnal tidak ditemukan.")
    finally:
        conn.close()


def get_entry(user_id, entry_id):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM journal_entries WHERE id = ? AND user_id = ?",
            (entry_id, user_id),
        ).fetchone()
    finally:
        conn.close()
    return _to_dict(row) if row else None


# ---------- Riwayat & pencarian ----------
def _escape_like(kata):
    return kata.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def search_entries(user_id, query="", section=None, limit=SEARCH_LIMIT):
    if section is not None and section not in SECTIONS:
        raise ValueError("Bagian refleksi tidak dikenal.")

    syarat = ["user_id = ?"]
    parameter = [user_id]
    for kata in (query or "").split()[:MAX_SEARCH_WORDS]:
        pola = f"%{_escape_like(kata)}%"
        syarat.append("(" + " OR ".join(f"{kolom} LIKE ? ESCAPE '\\'"
                                        for kolom in _TEXT_COLUMNS) + ")")
        parameter.extend([pola] * len(_TEXT_COLUMNS))
    if section is not None:
        syarat.append(f"{section} IS NOT NULL")          # nama kolom dari daftar tetap, aman
    where = " AND ".join(syarat)

    conn = get_connection()
    try:
        total = conn.execute(
            f"SELECT COUNT(*) FROM journal_entries WHERE {where}", parameter
        ).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM journal_entries WHERE {where} "
            "ORDER BY entry_date DESC, id DESC LIMIT ?", parameter + [limit],
        ).fetchall()
    finally:
        conn.close()
    return {"entries": [_to_dict(r) for r in rows], "total": total}

def get_summary(user_id, today=None):
    today = today or date.today()
    awal = f"{today.year:04d}-{today.month:02d}-01"
    akhir = f"{today.year:04d}-{today.month:02d}-{calendar.monthrange(today.year, today.month)[1]:02d}"
    conn = get_connection()
    try:
        jumlah = conn.execute(
            "SELECT COUNT(*) AS total, "
            "COALESCE(SUM(CASE WHEN entry_date BETWEEN ? AND ? THEN 1 END), 0) AS bulan_ini "
            "FROM journal_entries WHERE user_id = ?", (awal, akhir, user_id),
        ).fetchone()
        terbaru = conn.execute(
            "SELECT id, title, entry_date FROM journal_entries WHERE user_id = ? "
            "ORDER BY entry_date DESC, id DESC LIMIT 1", (user_id,),
        ).fetchone()
    finally:
        conn.close()
    return {"total": jumlah["total"], "this_month": jumlah["bulan_ini"],
            "latest": dict(terbaru) if terbaru else None}