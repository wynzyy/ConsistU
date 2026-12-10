import calendar
import re
from datetime import date, datetime

from database.db import get_connection

INCOME_CATEGORIES = ("Uang Saku", "Beasiswa", "Gaji", "Other Income")
EXPENSE_CATEGORIES = ("Food", "Transportation", "Education",
                      "Entertainment", "Shopping", "Other Expenses")
CATEGORIES = {"income": INCOME_CATEGORIES, "expense": EXPENSE_CATEGORIES}
TYPE_LABELS = {"income": "Pemasukan", "expense": "Pengeluaran"}

MAX_AMOUNT = 10_000_000_000
MAX_DESCRIPTION = 100
LIST_LIMIT = 200


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ---------- Nominal ----------
def format_rupiah(angka):
    tanda = "-" if angka < 0 else ""
    return f"{tanda}Rp {abs(angka):,}".replace(",", ".")


def parse_amount(nilai):
    salah_format = ValueError(
        "Nominal harus berupa angka bulat rupiah tanpa desimal, contoh 25000 atau 25.000.")
    if isinstance(nilai, bool) or isinstance(nilai, float):
        raise salah_format
    if isinstance(nilai, int):
        jumlah = nilai
    else:
        teks = re.sub(r"^rp\.?\s*", "", str(nilai or "").strip(), flags=re.IGNORECASE).strip()
        # Angka polos, atau angka dengan pemisah ribuan (kelompok tepat 3 digit)
        if not re.fullmatch(r"[0-9]+|[0-9]{1,3}(?:[.,][0-9]{3})+", teks):
            raise salah_format
        jumlah = int(re.sub(r"[.,]", "", teks))
    if jumlah <= 0:
        raise ValueError("Nominal harus lebih dari 0.")
    if jumlah > MAX_AMOUNT:
        raise ValueError(f"Nominal maksimal {format_rupiah(MAX_AMOUNT)}.")
    return jumlah


# ---------- Validasi ----------
def _validate(tx_type, category, amount, description, tx_date):
    if tx_type not in CATEGORIES:
        raise ValueError("Jenis transaksi harus Pemasukan atau Pengeluaran.")
    if category not in CATEGORIES[tx_type]:
        raise ValueError("Kategori tidak sesuai dengan jenis transaksi.")
    jumlah = parse_amount(amount)

    keterangan = (description or "").strip() or None
    if keterangan is not None and len(keterangan) > MAX_DESCRIPTION:
        raise ValueError(f"Keterangan maksimal {MAX_DESCRIPTION} karakter.")

    tx_date = (tx_date or date.today().isoformat()).strip()
    try:
        tanggal = date.fromisoformat(tx_date)
    except ValueError:
        raise ValueError("Format tanggal harus YYYY-MM-DD, contoh 2026-12-09.")
    if tanggal > date.today():
        raise ValueError("Tanggal transaksi tidak boleh tanggal yang belum tiba.")
    return tx_type, category, jumlah, keterangan, tx_date


def _month_range(month):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}", month or ""):
        raise ValueError("Bulan harus berformat YYYY-MM, contoh 2026-12.")
    tahun, bulan = int(month[:4]), int(month[5:])
    if not 1 <= bulan <= 12 or tahun < 1:
        raise ValueError("Bulan tidak valid.")
    akhir = calendar.monthrange(tahun, bulan)[1]
    return f"{tahun:04d}-{bulan:02d}-01", f"{tahun:04d}-{bulan:02d}-{akhir:02d}"


# ---------- CRUD ----------
def add_transaction(user_id, tx_type, category, amount, description="", tx_date=None):
    tx_type, category, jumlah, keterangan, tx_date = _validate(
        tx_type, category, amount, description, tx_date)
    waktu = now_str()
    conn = get_connection()
    try:
        with conn:
            cursor = conn.execute(
                "INSERT INTO transactions (user_id, tx_type, category, amount, description, "
                "tx_date, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (user_id, tx_type, category, jumlah, keterangan, tx_date, waktu, waktu),
            )
            return cursor.lastrowid
    finally:
        conn.close()


def update_transaction(user_id, tx_id, tx_type, category, amount, description="", tx_date=None):
    tx_type, category, jumlah, keterangan, tx_date = _validate(
        tx_type, category, amount, description, tx_date)
    conn = get_connection()
    try:
        with conn:
            cursor = conn.execute(
                "UPDATE transactions SET tx_type = ?, category = ?, amount = ?, description = ?, "
                "tx_date = ?, updated_at = ? WHERE id = ? AND user_id = ?",
                (tx_type, category, jumlah, keterangan, tx_date, now_str(), tx_id, user_id),
            )
            if cursor.rowcount == 0:
                raise ValueError("Transaksi tidak ditemukan.")
    finally:
        conn.close()


def delete_transaction(user_id, tx_id):
    conn = get_connection()
    try:
        with conn:
            cursor = conn.execute(
                "DELETE FROM transactions WHERE id = ? AND user_id = ?", (tx_id, user_id))
            if cursor.rowcount == 0:
                raise ValueError("Transaksi tidak ditemukan.")
    finally:
        conn.close()


def get_transaction(user_id, tx_id):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM transactions WHERE id = ? AND user_id = ?", (tx_id, user_id)
        ).fetchone()
    finally:
        conn.close()
    return dict(row) if row else None


# ---------- Riwayat dengan filter ----------
def list_transactions(user_id, month=None, tx_type=None, category=None, limit=LIST_LIMIT):
    if tx_type is not None and tx_type not in CATEGORIES:
        raise ValueError("Jenis transaksi harus Pemasukan atau Pengeluaran.")
    if category is not None and category not in INCOME_CATEGORIES + EXPENSE_CATEGORIES:
        raise ValueError("Kategori tidak dikenal.")

    syarat, parameter = ["user_id = ?"], [user_id]
    if month is not None:
        awal, akhir = _month_range(month)
        syarat.append("tx_date BETWEEN ? AND ?")
        parameter += [awal, akhir]
    if tx_type is not None:
        syarat.append("tx_type = ?")
        parameter.append(tx_type)
    if category is not None:
        syarat.append("category = ?")
        parameter.append(category)
    where = " AND ".join(syarat)

    conn = get_connection()
    try:
        agregat = conn.execute(
            "SELECT COUNT(*) AS jumlah, "
            "COALESCE(SUM(CASE WHEN tx_type = 'income' THEN amount END), 0) AS pemasukan, "
            "COALESCE(SUM(CASE WHEN tx_type = 'expense' THEN amount END), 0) AS pengeluaran "
            f"FROM transactions WHERE {where}", parameter,
        ).fetchone()
        rows = conn.execute(
            f"SELECT * FROM transactions WHERE {where} "
            "ORDER BY tx_date DESC, id DESC LIMIT ?", parameter + [limit],
        ).fetchall()
    finally:
        conn.close()
    return {"transactions": [dict(r) for r in rows], "total": agregat["jumlah"],
            "income_total": agregat["pemasukan"], "expense_total": agregat["pengeluaran"]}


# ---------- Saldo & ringkasan ----------
def get_balance(user_id):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT COALESCE(SUM(CASE WHEN tx_type = 'income' THEN amount END), 0) AS pemasukan, "
            "COALESCE(SUM(CASE WHEN tx_type = 'expense' THEN amount END), 0) AS pengeluaran "
            "FROM transactions WHERE user_id = ?", (user_id,),
        ).fetchone()
    finally:
        conn.close()
    return {"income": row["pemasukan"], "expense": row["pengeluaran"],
            "balance": row["pemasukan"] - row["pengeluaran"]}


def get_summary(user_id, month=None):
    syarat, parameter = ["user_id = ?"], [user_id]
    if month is not None:
        awal, akhir = _month_range(month)
        syarat.append("tx_date BETWEEN ? AND ?")
        parameter += [awal, akhir]
    where = " AND ".join(syarat)

    conn = get_connection()
    try:
        total = conn.execute(
            "SELECT COALESCE(SUM(CASE WHEN tx_type = 'income' THEN amount END), 0) AS pemasukan, "
            "COALESCE(SUM(CASE WHEN tx_type = 'expense' THEN amount END), 0) AS pengeluaran "
            f"FROM transactions WHERE {where}", parameter,
        ).fetchone()
        rows = conn.execute(
            f"SELECT category, SUM(amount) AS jumlah FROM transactions WHERE {where} "
            "AND tx_type = 'expense' GROUP BY category ORDER BY jumlah DESC, category", parameter,
        ).fetchall()
    finally:
        conn.close()

    pengeluaran = total["pengeluaran"]
    return {
        "income": total["pemasukan"], "expense": pengeluaran,
        "net": total["pemasukan"] - pengeluaran,
        "expense_by_category": [
            {"category": r["category"], "amount": r["jumlah"],
             "share": r["jumlah"] / pengeluaran if pengeluaran else 0.0}
            for r in rows],
    }


def get_monthly_series(user_id, months=6, today=None):
    if not isinstance(months, int) or not 1 <= months <= 24:
        raise ValueError("Jumlah bulan harus 1 sampai 24.")
    today = today or date.today()

    daftar = []                                   # (tahun, bulan) dari yang tertua
    tahun, bulan = today.year, today.month
    for _ in range(months):
        daftar.append((tahun, bulan))
        bulan -= 1
        if bulan == 0:
            tahun, bulan = tahun - 1, 12
    daftar.reverse()
    awal = f"{daftar[0][0]:04d}-{daftar[0][1]:02d}-01"
    akhir = _month_range(f"{daftar[-1][0]:04d}-{daftar[-1][1]:02d}")[1]

    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT substr(tx_date, 1, 7) AS bulan, tx_type, SUM(amount) AS jumlah "
            "FROM transactions WHERE user_id = ? AND tx_date BETWEEN ? AND ? "
            "GROUP BY bulan, tx_type", (user_id, awal, akhir),
        ).fetchall()
    finally:
        conn.close()
    jumlah = {(r["bulan"], r["tx_type"]): r["jumlah"] for r in rows}

    hasil = []
    for tahun, bulan in daftar:
        kunci = f"{tahun:04d}-{bulan:02d}"
        masuk = jumlah.get((kunci, "income"), 0)
        keluar = jumlah.get((kunci, "expense"), 0)
        hasil.append({"month": kunci, "income": masuk, "expense": keluar, "net": masuk - keluar})
    return hasil