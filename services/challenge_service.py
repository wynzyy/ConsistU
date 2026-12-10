import sqlite3
from datetime import date, timedelta

from database.db import get_connection
from services import achievement_service, habit_service

PROGRAMS = {
    7:   {"name": "7 Days Challenge",   "level": "Pemula",
          "badge": "getting_started"},
    30:  {"name": "30 Days Challenge",  "level": "Menengah",
          "badge": "consistency_builder"},
    100: {"name": "100 Days Challenge", "level": "Lanjutan",
          "badge": "consistency_master"},
}


def get_programs():
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT code, name, bonus_points FROM achievements WHERE kind = 'challenge'"
        ).fetchall()
    finally:
        conn.close()
    info = {row["code"]: row for row in rows}
    return [
        {"days": days, "name": p["name"], "level": p["level"],
         "badge_code": p["badge"], "badge_name": info[p["badge"]]["name"],
         "bonus_points": info[p["badge"]]["bonus_points"]}
        for days, p in PROGRAMS.items()
    ]


# ---------- Memulai tantangan ----------
def start_challenge(user_id, days, habit_ids, today=None):
    if days not in PROGRAMS:
        raise ValueError("Program tantangan tidak dikenal.")
    habit_ids = list(dict.fromkeys(habit_ids))          # buang duplikat, urutan tetap
    if not habit_ids:
        raise ValueError("Pilih minimal satu kebiasaan.")

    habits = {h["id"]: h for h in habit_service.get_habits(user_id)}
    for habit_id in habit_ids:
        habit = habits.get(habit_id)                    # hanya kebiasaan milik user ini
        if habit is None:
            raise ValueError("Kebiasaan tidak ditemukan.")
        if habit["schedule_type"] == "weekly_target":
            raise ValueError(f"\"{habit['name']}\" memakai target mingguan dan "
                             "tidak bisa dimasukkan ke tantangan harian.")

    today = today or date.today()
    kemarin = (today - timedelta(days=1)).isoformat()
    conn = get_connection()
    try:
        with conn:
            try:
                cursor = conn.execute(
                    "INSERT INTO challenges (user_id, days, start_date, evaluated_until) "
                    "VALUES (?, ?, ?, ?)",
                    (user_id, days, today.isoformat(), kemarin),
                )
            except sqlite3.IntegrityError:              # indeks unik: sudah ada yang aktif
                raise ValueError(f"{PROGRAMS[days]['name']} masih berjalan.")
            conn.executemany(
                "INSERT INTO challenge_habits (challenge_id, user_id, habit_id) "
                "VALUES (?, ?, ?)",
                [(cursor.lastrowid, user_id, hid) for hid in habit_ids],
            )
            return cursor.lastrowid
    finally:
        conn.close()


# ---------- Mengevaluasi progres ----------
def _logged_by_day(conn, user_id, habit_ids, first_day, last_day):
    marks = ",".join("?" * len(habit_ids))
    rows = conn.execute(
        "SELECT habit_id, log_date FROM habit_logs WHERE user_id = ? "
        f"AND habit_id IN ({marks}) AND log_date BETWEEN ? AND ?",
        (user_id, *habit_ids, first_day, last_day),
    ).fetchall()
    hasil = {}
    for row in rows:
        hasil.setdefault(row["log_date"], set()).add(row["habit_id"])
    return hasil


def _done_count(conn, challenge_id):
    return conn.execute(
        "SELECT COUNT(*) FROM challenge_logs WHERE challenge_id = ? AND status = 'done'",
        (challenge_id,),
    ).fetchone()[0]


def _finish(conn, user_id, challenge, status, end_date):
    conn.execute("UPDATE challenges SET status = ?, end_date = ? WHERE id = ?",
                 (status, end_date, challenge["id"]))
    program = PROGRAMS[challenge["days"]]
    badge = None
    if status == "completed":
        badge = achievement_service.grant_achievement(conn, user_id, program["badge"])
    return {"type": status, "days": challenge["days"], "program": program["name"],
            "date": end_date, "badge": badge,
            "done_days": _done_count(conn, challenge["id"])}


def _advance(conn, user_id, challenge, habits, today):
    ids = [r["habit_id"] for r in conn.execute(
        "SELECT habit_id FROM challenge_habits WHERE challenge_id = ?",
        (challenge["id"],))]
    selected = [habits[i] for i in ids if i in habits]
    if not selected:                     # semua kebiasaan terpilih sudah dihapus
        return _finish(conn, user_id, challenge, "failed", today.isoformat())

    # Hasil setelah evaluated_until belum final (hanya hari ini): hitung ulang
    conn.execute("DELETE FROM challenge_logs WHERE challenge_id = ? AND log_date > ?",
                 (challenge["id"], challenge["evaluated_until"]))
    done = _done_count(conn, challenge["id"])

    day = date.fromisoformat(challenge["evaluated_until"]) + timedelta(days=1)
    logged = {}
    if day <= today:
        logged = _logged_by_day(conn, user_id, [h["id"] for h in selected],
                                day.isoformat(), today.isoformat())
    while day <= today:
        wajib = [h for h in selected if habit_service.is_required_on(h, day)]
        if wajib:                        # hari tanpa kewajiban dilewati begitu saja
            selesai = logged.get(day.isoformat(), set())
            if all(h["id"] in selesai for h in wajib):
                conn.execute(
                    "INSERT INTO challenge_logs (user_id, challenge_id, log_date, status) "
                    "VALUES (?, ?, ?, 'done')", (user_id, challenge["id"], day.isoformat()))
                done += 1
                if done >= challenge["days"]:
                    return _finish(conn, user_id, challenge, "completed", day.isoformat())
            elif day < today:            # hari ini belum selesai = belum gagal
                conn.execute(
                    "INSERT INTO challenge_logs (user_id, challenge_id, log_date, status) "
                    "VALUES (?, ?, ?, 'missed')", (user_id, challenge["id"], day.isoformat()))
                return _finish(conn, user_id, challenge, "failed", day.isoformat())
        day += timedelta(days=1)

    # Semua hari sebelum hari ini sekarang final
    kemarin = (today - timedelta(days=1)).isoformat()
    conn.execute("UPDATE challenges SET evaluated_until = ? "
                 "WHERE id = ? AND evaluated_until < ?", (kemarin, challenge["id"], kemarin))
    return None


def sync_challenges(user_id, today=None):
    today = today or date.today()
    habits = {h["id"]: h for h in habit_service.get_habits(user_id)}
    kejadian = []
    conn = get_connection()
    try:
        with conn:                       # satu transaksi untuk semua tantangan
            aktif = conn.execute(
                "SELECT * FROM challenges WHERE user_id = ? AND status = 'active' "
                "ORDER BY id", (user_id,)).fetchall()
            for challenge in aktif:
                hasil = _advance(conn, user_id, challenge, habits, today)
                if hasil:
                    kejadian.append(hasil)
    finally:
        conn.close()
    return kejadian


# ---------- Data untuk halaman Challenges ----------
def get_challenges(user_id, today=None):
    today = today or date.today()
    habits = {h["id"]: h for h in habit_service.get_habits(user_id)}
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT c.*, (SELECT COUNT(*) FROM challenge_logs l "
            "             WHERE l.challenge_id = c.id AND l.status = 'done') AS done_days "
            "FROM challenges c WHERE c.user_id = ? ORDER BY c.id DESC", (user_id,),
        ).fetchall()
        hasil = []
        for row in rows:
            item = dict(row)
            item["program"] = PROGRAMS[item["days"]]["name"]
            ids = [r["habit_id"] for r in conn.execute(
                "SELECT habit_id FROM challenge_habits WHERE challenge_id = ?", (row["id"],))]
            terpilih = [habits[i] for i in ids if i in habits]
            item["habit_names"] = [h["name"] for h in terpilih]
            item["today_items"] = []
            if item["status"] == "active":
                for habit in terpilih:
                    if habit_service.is_required_on(habit, today):
                        item["today_items"].append({
                            "name": habit["name"],
                            "done": habit_service.is_completed(
                                user_id, habit["id"], today.isoformat()),
                        })
            hasil.append(item)
    finally:
        conn.close()
    return hasil


def event_lines(events):
    baris = []
    for e in events:
        if e["type"] == "completed":
            baris.append(f"🏆 {e['program']} selesai!")
            if e["badge"]:
                baris.append(f"🏅 {e['badge']['name']}  (+{e['badge']['bonus_points']} poin)")
        else:
            baris.append(f"💔 {e['program']} gagal (progres {e['done_days']}/{e['days']}). "
                         "Kamu bisa memulainya lagi.")
    return baris