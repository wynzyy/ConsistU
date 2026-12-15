import sqlite3
from datetime import date, timedelta

from database.db import get_connection
from services import achievement_service, habit_service

PROGRAMS = {
    7: {
        "name": "7 Days Challenge", 
        "level": "Pemula", "badge": "getting_started",
         "prerequisite": None
    },
    30: {
        "name": "30 Days Challenge", 
        "level": "Menengah", "badge": "consistency_builder", 
        "prerequisite": 7
    },
    100: {
        "name": "100 Days Challenge",
        "level": "Lanjutan", "badge": "consistency_master", 
        "prerequisite": 30
    }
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
    return [{"days": days, "name": p["name"], "level": p["level"],
             "prerequisite": p["prerequisite"],
             "badge_code": p["badge"], "badge_name": info[p["badge"]]["name"],
             "bonus_points": info[p["badge"]]["bonus_points"]}
            for days, p in PROGRAMS.items()]


def _habit_ids(conn, challenge_id):
    return [r["habit_id"] for r in conn.execute(
        "SELECT habit_id FROM challenge_habits WHERE challenge_id = ? ORDER BY habit_id",
        (challenge_id,))]


def _latest_completed(conn, user_id, days):
    return conn.execute(
        "SELECT * FROM challenges WHERE user_id = ? AND days = ? AND status = 'completed' "
        "ORDER BY end_date DESC, id DESC LIMIT 1", (user_id, days)).fetchone()


def _continuity(conn, user_id, parent, ids, today):
    if not ids:
        return 0, True
    first = date.fromisoformat(parent["end_date"]) + timedelta(days=1)
    last = today - timedelta(days=1)
    if first > last:
        return 0, False
    habits = {h["id"]: h for h in habit_service.get_habits(user_id)}
    if any(hid not in habits for hid in ids):
        return 0, True
    logged = _logged_by_day(conn, user_id, ids, first.isoformat(), last.isoformat())
    count = 0
    day = first
    while day <= last:
        required = [habits[hid] for hid in ids if habit_service.is_required_on(habits[hid], day)]
        if required:
            done = logged.get(day.isoformat(), set())
            if not all(h["id"] in done for h in required):
                return 0, True
            count += 1
        day += timedelta(days=1)
    return count, False


def start_challenge(user_id, days, habit_ids=None, today=None):
    if days not in PROGRAMS:
        raise ValueError("Program tantangan tidak dikenal.")
    today = today or date.today()
    today_text = today.isoformat()
    yesterday = (today - timedelta(days=1)).isoformat()
    conn = get_connection()
    try:
        with conn:
            active = conn.execute(
                "SELECT days FROM challenges WHERE user_id = ? AND status = 'active' LIMIT 1",
                (user_id,)).fetchone()
            if active:
                raise ValueError("Selesaikan atau gagalkan tantangan yang sedang aktif terlebih dahulu.")

            parent = None
            carried_days = 0
            if days == 7:
                ids = list(dict.fromkeys(habit_ids or []))
                if not ids:
                    raise ValueError("Pilih minimal satu kebiasaan.")
            else:
                prerequisite = PROGRAMS[days]["prerequisite"]
                parent = _latest_completed(conn, user_id, prerequisite)
                if parent is None:
                    raise ValueError(f"Selesaikan tantangan {prerequisite} hari terlebih dahulu.")
                ids = _habit_ids(conn, parent["id"])
                if not ids:
                    raise ValueError("Kebiasaan dari tantangan sebelumnya tidak ditemukan.")
                extra_days, broken = _continuity(conn, user_id, parent, ids, today)
                previous_total = parent["carried_days"] + _done_count(conn, parent["id"])
                carried_days = 0 if broken else min(days, previous_total + extra_days)

            habits = {h["id"]: h for h in habit_service.get_habits(user_id)}
            for hid in ids:
                habit = habits.get(hid)
                if habit is None:
                    raise ValueError("Salah satu kebiasaan tantangan sebelumnya sudah tidak tersedia.")
                if habit["schedule_type"] == "weekly_target":
                    raise ValueError(f'"{habit["name"]}" memakai target mingguan dan tidak bisa dimasukkan ke tantangan harian.')

            evaluated_until = max(yesterday, parent["end_date"]) if parent else yesterday
            cursor = conn.execute(
                "INSERT INTO challenges (user_id, days, start_date, evaluated_until, carried_days, parent_id) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (user_id, days, today_text, evaluated_until, carried_days, parent["id"] if parent else None))
            challenge_id = cursor.lastrowid
            conn.executemany(
                "INSERT INTO challenge_habits (challenge_id, user_id, habit_id) VALUES (?, ?, ?)",
                [(challenge_id, user_id, hid) for hid in ids])
            if carried_days >= days:
                conn.execute("UPDATE challenges SET status = 'completed', end_date = ? WHERE id = ?",
                             (yesterday, challenge_id))
                achievement_service.grant_achievement(conn, user_id, PROGRAMS[days]["badge"])
            return challenge_id
    except sqlite3.IntegrityError as exc:
        raise ValueError("Tantangan tidak dapat dimulai karena ada data aktif yang bertabrakan.") from exc
    finally:
        conn.close()


def _logged_by_day(conn, user_id, habit_ids, first_day, last_day):
    if not habit_ids:
        return {}
    marks = ",".join("?" * len(habit_ids))
    rows = conn.execute(
        "SELECT habit_id, log_date FROM habit_logs WHERE user_id = ? "
        f"AND habit_id IN ({marks}) AND log_date BETWEEN ? AND ?",
        (user_id, *habit_ids, first_day, last_day)).fetchall()
    result = {}
    for row in rows:
        result.setdefault(row["log_date"], set()).add(row["habit_id"])
    return result


def _done_count(conn, challenge_id):
    return conn.execute(
        "SELECT COUNT(*) FROM challenge_logs WHERE challenge_id = ? AND status = 'done'",
        (challenge_id,)).fetchone()[0]


def _finish(conn, user_id, challenge, status, end_date):
    conn.execute("UPDATE challenges SET status = ?, end_date = ? WHERE id = ?",
                 (status, end_date, challenge["id"]))
    program = PROGRAMS[challenge["days"]]
    badge = achievement_service.grant_achievement(conn, user_id, program["badge"]) if status == "completed" else None
    return {"type": status, "days": challenge["days"], "program": program["name"],
            "date": end_date, "badge": badge,
            "done_days": challenge["carried_days"] + _done_count(conn, challenge["id"])}


def _advance(conn, user_id, challenge, habits, today):
    ids = _habit_ids(conn, challenge["id"])
    if not ids or any(hid not in habits for hid in ids):
        return _finish(conn, user_id, challenge, "failed", today.isoformat())
    selected = [habits[hid] for hid in ids]
    conn.execute("DELETE FROM challenge_logs WHERE challenge_id = ? AND log_date > ?",
                 (challenge["id"], challenge["evaluated_until"]))
    done = _done_count(conn, challenge["id"])
    day = date.fromisoformat(challenge["evaluated_until"]) + timedelta(days=1)
    logged = _logged_by_day(conn, user_id, ids, day.isoformat(), today.isoformat()) if day <= today else {}
    while day <= today:
        required = [h for h in selected if habit_service.is_required_on(h, day)]
        if required:
            completed = logged.get(day.isoformat(), set())
            if all(h["id"] in completed for h in required):
                conn.execute(
                    "INSERT INTO challenge_logs (user_id, challenge_id, log_date, status) VALUES (?, ?, ?, 'done')",
                    (user_id, challenge["id"], day.isoformat()))
                done += 1
                if challenge["carried_days"] + done >= challenge["days"]:
                    return _finish(conn, user_id, challenge, "completed", day.isoformat())
            elif day < today:
                conn.execute(
                    "INSERT INTO challenge_logs (user_id, challenge_id, log_date, status) VALUES (?, ?, ?, 'missed')",
                    (user_id, challenge["id"], day.isoformat()))
                return _finish(conn, user_id, challenge, "failed", day.isoformat())
        day += timedelta(days=1)
    yesterday = (today - timedelta(days=1)).isoformat()
    conn.execute("UPDATE challenges SET evaluated_until = ? WHERE id = ? AND evaluated_until < ?",
                 (yesterday, challenge["id"], yesterday))
    return None


def sync_challenges(user_id, today=None):
    today = today or date.today()
    habits = {h["id"]: h for h in habit_service.get_habits(user_id)}
    events = []
    conn = get_connection()
    try:
        with conn:
            active = conn.execute(
                "SELECT * FROM challenges WHERE user_id = ? AND status = 'active' ORDER BY id",
                (user_id,)).fetchall()
            for challenge in active:
                event = _advance(conn, user_id, challenge, habits, today)
                if event:
                    events.append(event)
    finally:
        conn.close()
    return events


def get_challenges(user_id, today=None):
    today = today or date.today()
    habits = {h["id"]: h for h in habit_service.get_habits(user_id)}
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT c.*, (SELECT COUNT(*) FROM challenge_logs l WHERE l.challenge_id = c.id "
            "AND l.status = 'done') AS done_days FROM challenges c "
            "WHERE c.user_id = ? ORDER BY c.id DESC", (user_id,)).fetchall()
        results = []
        for row in rows:
            item = dict(row)
            item["program"] = PROGRAMS[item["days"]]["name"]
            item["total_progress"] = item["carried_days"] + item["done_days"]
            ids = _habit_ids(conn, row["id"])
            selected = [habits[i] for i in ids if i in habits]
            item["habit_ids"] = ids
            item["habit_names"] = [h["name"] for h in selected]
            item["today_items"] = []
            if item["status"] == "active":
                for habit in selected:
                    if habit_service.is_required_on(habit, today):
                        item["today_items"].append({"name": habit["name"],
                            "done": habit_service.is_completed(user_id, habit["id"], today.isoformat())})
            results.append(item)
        latest = {days: next((r for r in results if r["days"] == days and r["status"] == "completed"), None)
                  for days in PROGRAMS}
        for days in PROGRAMS:
            # Attach availability metadata to the most recent run of each program, if present.
            current = next((r for r in results if r["days"] == days), None)
            prerequisite = PROGRAMS[days]["prerequisite"]
            current_completed = latest[prerequisite] if prerequisite else None
            can_start = (days == 7 or current_completed is not None)
            if current is not None:
                current["unlocked"] = can_start
                current["blocked_reason"] = None if can_start else f"Selesaikan tantangan {prerequisite} hari terlebih dahulu."
        return results
    finally:
        conn.close()


def event_lines(events):
    lines = []
    for event in events:
        if event["type"] == "completed":
            lines.append(f"🏆 {event['program']} selesai!")
            if event["badge"]:
                lines.append(f"🏅 {event['badge']['name']} (+{event['badge']['bonus_points']} poin)")
        else:
            lines.append(f"💔 {event['program']} gagal (progres {event['done_days']}/{event['days']}). Kamu bisa memulainya lagi.")
    return lines
