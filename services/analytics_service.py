from datetime import date, timedelta

from database.db import get_connection
from services import habit_service

VALID_RANGES = (7, 30, 100)      # pilihan rentang hari untuk grafik dan peringkat


def _rate(done, total):
    return done / total if total else None

def _monday(day):
    return day - timedelta(days=day.weekday())

def _logs_by_day(user_id, first, last):
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT habit_id, log_date FROM habit_logs "
            "WHERE user_id = ? AND log_date BETWEEN ? AND ?",
            (user_id, first.isoformat(), last.isoformat()),
        ).fetchall()
    finally:
        conn.close()
    hasil = {}
    for row in rows:
        hasil.setdefault(row["log_date"], set()).add(row["habit_id"])
    return hasil


# ---------- Deret harian & mingguan ----------
def get_daily_series(user_id, first, last):
    if first > last:
        raise ValueError("Rentang tanggal tidak valid.")
    habits = habit_service.get_habits(user_id)
    per_hari = _logs_by_day(user_id, first, last)

    deret = []
    day = first
    while day <= last:
        selesai_ids = per_hari.get(day.isoformat(), set())
        total = done = extra = 0
        for habit in habits:
            selesai = habit["id"] in selesai_ids
            if habit_service.is_required_on(habit, day):
                total += 1
                done += int(selesai)
            elif selesai:
                extra += 1
        deret.append({"date": day, "total": total, "done": done,
                      "extra": extra, "rate": _rate(done, total)})
        day += timedelta(days=1)
    return deret


def get_weekly_series(user_id, weeks=8, today=None):
    if not isinstance(weeks, int) or not 1 <= weeks <= 52:
        raise ValueError("Jumlah minggu harus 1 sampai 52.")
    today = today or date.today()
    this_monday = _monday(today)
    first_monday = this_monday - timedelta(weeks=weeks - 1)

    per_minggu = {}
    for baris in get_daily_series(user_id, first_monday, today):
        senin = _monday(baris["date"])
        agregat = per_minggu.setdefault(senin, {"total": 0, "done": 0})
        agregat["total"] += baris["total"]
        agregat["done"] += baris["done"]

    return [{"week_start": senin, "total": a["total"], "done": a["done"],
             "rate": _rate(a["done"], a["total"])}
            for senin, a in sorted(per_minggu.items())]


# ---------- Ringkasan (kartu statistik) ----------
def _aggregate(rows):
    total = sum(r["total"] for r in rows)
    done = sum(r["done"] for r in rows)
    return {"total": total, "done": done, "rate": _rate(done, total)}


def get_overall_streak(user_id, today=None):
    today = today or date.today()
    habits = habit_service.get_habits(user_id)
    if not habits:
        return {"current": 0, "longest": 0}
    first = min(date.fromisoformat(h["start_date"]) for h in habits)
    if first > today:
        return {"current": 0, "longest": 0}

    current = longest = 0
    for baris in get_daily_series(user_id, first, today):
        if baris["total"] == 0:
            continue                         # tidak ada target: dilewati
        if baris["done"] == baris["total"]:
            current += 1
            longest = max(longest, current)
        elif baris["date"] != today:         # hari ini belum selesai = belum terlewat
            current = 0
    return {"current": current, "longest": longest}


def get_overview(user_id, today=None):
    today = today or date.today()
    monday = _monday(today)
    month_start = today.replace(day=1)

    rows = get_daily_series(user_id, min(monday, month_start), today)
    per_tanggal = {r["date"]: r for r in rows}

    def sejak(awal):
        return _aggregate([r for tgl, r in per_tanggal.items() if tgl >= awal])

    conn = get_connection()
    try:
        total_selesai = conn.execute(
            "SELECT COUNT(*) FROM habit_logs WHERE user_id = ?", (user_id,)
        ).fetchone()[0]
        selesai_bulan = conn.execute(
            "SELECT COUNT(*) FROM habit_logs WHERE user_id = ? AND log_date BETWEEN ? AND ?",
            (user_id, month_start.isoformat(), today.isoformat()),
        ).fetchone()[0]
    finally:
        conn.close()

    return {
        "today": _aggregate([per_tanggal[today]]),
        "week": sejak(monday),
        "month": sejak(month_start),
        "completions_total": total_selesai,
        "completions_month": selesai_bulan,
        "streak": get_overall_streak(user_id, today),
    }


# ---------- Peringkat konsistensi per kebiasaan ----------
def get_habit_rates(user_id, days=30, today=None):
    if days not in VALID_RANGES:
        raise ValueError("Rentang harus 7, 30, atau 100 hari.")
    today = today or date.today()
    range_first = today - timedelta(days=days - 1)
    habits = habit_service.get_habits(user_id)
    per_hari = _logs_by_day(user_id, range_first, today)

    items = []
    for habit in habits:
        awal = max(range_first, date.fromisoformat(habit_service.schedule_since(habit)))
        if awal > today:
            continue
        selesai_tgl = {tgl for tgl, ids in per_hari.items() if habit["id"] in ids}

        if habit["schedule_type"] == "weekly_target":
            jumlah_hari = (today - awal).days + 1
            expected = habit["weekly_target"] * jumlah_hari / 7
            done = sum(1 for tgl in selesai_tgl if tgl >= awal.isoformat())
            rate = min(1.0, done / expected) if expected else None
            unit = "kali"
        else:
            expected = done = 0
            day = awal
            while day <= today:
                if habit_service.is_required_on(habit, day):
                    sudah = day.isoformat() in selesai_tgl
                    if day != today or sudah:        # hari ini yang belum selesai dilewati
                        expected += 1
                        done += int(sudah)
                day += timedelta(days=1)
            rate = _rate(done, expected)
            unit = "hari"
        items.append({"habit": habit, "expected": expected, "done": done,
                      "rate": rate, "unit": unit})

    ada_data = sorted((i for i in items if i["rate"] is not None),
                      key=lambda i: i["rate"], reverse=True)
    tanpa_data = [i for i in items if i["rate"] is None]
    return {
        "items": ada_data + tanpa_data,
        "most_consistent": ada_data[0] if ada_data else None,
        "lowest": ada_data[-1] if len(ada_data) >= 2 else None,
    }