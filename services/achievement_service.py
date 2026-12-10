from datetime import datetime

from database.db import get_connection

EARLY_BIRD_BEFORE = "07:00:00"   # jam batas Early Bird
DEFAULT_DAILY_TARGET = 3         # dipakai jika pengaturan target harian belum ada

# FROM + JOIN yang dipakai semua penghitung: hanya penyelesaian yang punya poin
_VALID_LOGS = (
    "FROM habit_logs l "
    "JOIN user_points p ON p.log_id = l.id AND p.user_id = l.user_id "
)


# ---------- Penghitung progres (satu fungsi per lencana) ----------
def _count_active_days(conn, user_id):
    return conn.execute(
        "SELECT COUNT(DISTINCT l.log_date) " + _VALID_LOGS + "WHERE l.user_id = ?",
        (user_id,),
    ).fetchone()[0]


def _count_early_days(conn, user_id):
    return conn.execute(
        "SELECT COUNT(DISTINCT l.log_date) " + _VALID_LOGS +
        "WHERE l.user_id = ? AND l.completed_at IS NOT NULL "
        "AND substr(l.completed_at, 1, 10) = l.log_date "
        "AND substr(l.completed_at, 12, 8) < ?",
        (user_id, EARLY_BIRD_BEFORE),
    ).fetchone()[0]


def _count_goal_days(conn, user_id):
    row = conn.execute(
        "SELECT daily_habit_target FROM user_settings WHERE user_id = ?", (user_id,)
    ).fetchone()
    target = row["daily_habit_target"] if row else DEFAULT_DAILY_TARGET
    return conn.execute(
        "SELECT COUNT(*) FROM ("
        "  SELECT l.log_date " + _VALID_LOGS + "WHERE l.user_id = ? "
        "  GROUP BY l.log_date HAVING COUNT(*) >= ?)",
        (user_id, target),
    ).fetchone()[0]


def _count_education(conn, user_id):
    return conn.execute(
        "SELECT COUNT(*) " + _VALID_LOGS +
        "JOIN habits h ON h.id = l.habit_id "
        "WHERE l.user_id = ? AND h.category = 'Education'",
        (user_id,),
    ).fetchone()[0]


# kode lencana -> fungsi penghitungnya (angka target ada di tabel achievements)
COUNTERS = {
    "first_week": _count_active_days,
    "early_bird": _count_early_days,
    "goal_crusher": _count_goal_days,
    "dedicated_learner": _count_education,
}


# ---------- Pemberian lencana ----------
def _now_local():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def grant_achievement(conn, user_id, code):
    ach = conn.execute(
        "SELECT id, code, name, bonus_points FROM achievements WHERE code = ?", (code,)
    ).fetchone()
    if ach is None:
        raise ValueError("Lencana tidak dikenal.")
    cursor = conn.execute(
        "INSERT OR IGNORE INTO user_achievements (user_id, achievement_id, earned_at) "
        "VALUES (?, ?, ?)", (user_id, ach["id"], _now_local()),
    )
    if cursor.rowcount == 0:
        return None                      # sudah dimiliki: tidak ada poin ganda
    conn.execute(
        "INSERT OR IGNORE INTO user_points "
        "(user_id, points, source_type, ref_key, description) "
        "VALUES (?, ?, 'achievement', ?, ?)",
        (user_id, ach["bonus_points"], ach["code"], "Lencana " + ach["name"]),
    )
    return {"code": ach["code"], "name": ach["name"],
            "bonus_points": ach["bonus_points"]}


def check_and_award(user_id):
    conn = get_connection()
    baru = []
    try:
        with conn:                       # satu transaksi
            belum = conn.execute(
                "SELECT code, target FROM achievements WHERE kind = 'habit' "
                "AND id NOT IN (SELECT achievement_id FROM user_achievements "
                "               WHERE user_id = ?) ORDER BY sort_order",
                (user_id,),
            ).fetchall()
            for row in belum:
                if COUNTERS[row["code"]](conn, user_id) >= row["target"]:
                    hasil = grant_achievement(conn, user_id, row["code"])
                    if hasil:
                        baru.append(hasil)
    finally:
        conn.close()
    return baru


# ---------- Data untuk halaman Achievements ----------
def get_all_achievements(user_id):
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT a.*, ua.earned_at FROM achievements a "
            "LEFT JOIN user_achievements ua "
            "  ON ua.achievement_id = a.id AND ua.user_id = ? "
            "ORDER BY a.sort_order", (user_id,),
        ).fetchall()
        hasil = []
        for row in rows:
            item = dict(row)
            counter = COUNTERS.get(item["code"])
            if counter is None:
                item["progress"] = None              # lencana tantangan
            elif item["earned_at"]:
                item["progress"] = item["target"]    # sudah diperoleh: penuh
            else:
                item["progress"] = min(counter(conn, user_id), item["target"])
            hasil.append(item)
    finally:
        conn.close()
    return hasil

def get_recent_achievements(user_id, limit=3):
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT a.code, a.name, a.bonus_points, ua.earned_at "
            "FROM user_achievements ua JOIN achievements a ON a.id = ua.achievement_id "
            "WHERE ua.user_id = ? ORDER BY ua.earned_at DESC, ua.id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
    finally:
        conn.close()
    hasil = []
    for row in rows:
        item = dict(row)
        item["earned_date"] = item["earned_at"][:10]
        hasil.append(item)
    return hasil