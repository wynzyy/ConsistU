import calendar
from datetime import date, datetime, timedelta
from services import points_service
from database.db import get_connection

CATEGORIES = ["Education", "Health", "Productivity",
              "Personal Development", "Lifestyle", "Other"]
SCHEDULE_TYPES = ["daily", "specific_days", "weekly_target", "custom"]
DAY_NAMES = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]   # 0 = Senin


# ---------- Pembantu ----------
def today_str():
    return date.today().isoformat()


def _parse_days(text):
    return [int(x) for x in text.split(",")] if text else []


def _row_to_habit(row):
    habit = dict(row)
    habit["days"] = _parse_days(habit["schedule_days"])
    return habit


def _validate(name, category, schedule_type, days, weekly_target, interval_days):
    if not name.strip():
        raise ValueError("Nama kebiasaan wajib diisi.")
    if len(name.strip()) > 60:
        raise ValueError("Nama kebiasaan maksimal 60 karakter.")
    if category not in CATEGORIES:
        raise ValueError("Kategori tidak dikenal.")
    if schedule_type not in SCHEDULE_TYPES:
        raise ValueError("Jenis jadwal tidak dikenal.")

    if schedule_type == "daily":
        return None, None, None
    if schedule_type == "specific_days":
        days = sorted(set(days or []))
        if not days or any(d not in range(7) for d in days):
            raise ValueError("Pilih minimal satu hari.")
        return ",".join(str(d) for d in days), None, None
    if schedule_type == "weekly_target":
        if not isinstance(weekly_target, int) or not 1 <= weekly_target <= 7:
            raise ValueError("Target mingguan harus 1 sampai 7 kali.")
        return None, weekly_target, None
    # custom: setiap N hari
    if not isinstance(interval_days, int) or not 2 <= interval_days <= 30:
        raise ValueError("Interval harus 2 sampai 30 hari.")
    return None, None, interval_days


# ---------- CRUD ----------
def add_habit(user_id, name, category="Other", description="",
              schedule_type="daily", days=None, weekly_target=None,
              interval_days=None):
    schedule_days, weekly_target, interval_days = _validate(
        name, category, schedule_type, days, weekly_target, interval_days)
    conn = get_connection()
    try:
        with conn:
            cursor = conn.execute(
                "INSERT INTO habits (user_id, name, description, category, "
                "schedule_type, schedule_days, weekly_target, interval_days, "
                "start_date, schedule_since) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (user_id, name.strip(), (description or "").strip() or None,
                 category, schedule_type, schedule_days, weekly_target,
                 interval_days, today_str(), today_str()),
            )
            return cursor.lastrowid
    finally:
        conn.close()

def add_recommended_habits(user_id, items):
    conn = get_connection()
    try:
        with conn:
            for name, category in items:
                conn.execute(
                    "INSERT INTO habits (user_id, name, category, schedule_type, "
                    "start_date, schedule_since) VALUES (?, ?, ?, 'daily', ?, ?)",
                    (user_id, name, category, today_str(), today_str()),
                )
    finally:
        conn.close()


def get_habits(user_id):
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM habits WHERE user_id = ? ORDER BY id", (user_id,)
        ).fetchall()
    finally:
        conn.close()
    return [_row_to_habit(r) for r in rows]


def get_habit(user_id, habit_id):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM habits WHERE id = ? AND user_id = ?",
            (habit_id, user_id),
        ).fetchone()
    finally:
        conn.close()
    return _row_to_habit(row) if row else None


def update_habit(user_id, habit_id, name, category, description,
                 schedule_type, days=None, weekly_target=None, interval_days=None):
    schedule_days, weekly_target, interval_days = _validate(
        name, category, schedule_type, days, weekly_target, interval_days)

    habit = get_habit(user_id, habit_id)          # sekaligus cek kepemilikan
    if habit is None:
        raise ValueError("Kebiasaan tidak ditemukan.")

    jadwal_baru = (schedule_type, schedule_days, weekly_target, interval_days)
    jadwal_lama = (habit["schedule_type"], habit["schedule_days"],
                   habit["weekly_target"], habit["interval_days"])
    schedule_since = _schedule_since(habit)
    if jadwal_baru != jadwal_lama:
        schedule_since = today_str()

    conn = get_connection()
    try:
        with conn:
            conn.execute(
                "UPDATE habits SET name = ?, description = ?, category = ?, "
                "schedule_type = ?, schedule_days = ?, weekly_target = ?, "
                "interval_days = ?, schedule_since = ? "
                "WHERE id = ? AND user_id = ?",
                (name.strip(), (description or "").strip() or None, category,
                 schedule_type, schedule_days, weekly_target, interval_days,
                 schedule_since, habit_id, user_id),
            )
    finally:
        conn.close()


def delete_habit(user_id, habit_id):
    conn = get_connection()
    try:
        with conn:
            cursor = conn.execute(
                "DELETE FROM habits WHERE id = ? AND user_id = ?",
                (habit_id, user_id),
            )
            if cursor.rowcount == 0:
                raise ValueError("Kebiasaan tidak ditemukan.")
    finally:
        conn.close()


# ---------- Jadwal ----------
def _week_start(day):
    return day - timedelta(days=day.weekday())


def is_scheduled_on(habit, day):
    if day < date.fromisoformat(habit["start_date"]):
        return False
    kind = habit["schedule_type"]
    if kind in ("daily", "weekly_target"):
        return True
    if kind == "specific_days":
        return day.weekday() in habit["days"]
    anchor = date.fromisoformat(_schedule_since(habit))
    return (day - anchor).days % habit["interval_days"] == 0


def describe_schedule(habit):
    kind = habit["schedule_type"]
    if kind == "daily":
        return "Setiap hari"
    if kind == "specific_days":
        return ", ".join(DAY_NAMES[d] for d in habit["days"])
    if kind == "weekly_target":
        return f"{habit['weekly_target']}x per minggu"
    return f"Setiap {habit['interval_days']} hari"


# ---------- Pencatatan ----------
def _check_date(log_date):
    try:
        parsed = date.fromisoformat(log_date)
    except ValueError:
        raise ValueError("Format tanggal harus YYYY-MM-DD.")
    if parsed > date.today():
        raise ValueError("Tidak bisa mencatat kebiasaan untuk tanggal yang belum tiba.")
    return parsed


def _earns_points(habit, day):
    if habit["schedule_type"] == "weekly_target":
        return True
    return _is_required_on(habit, day)


def complete_habit(user_id, habit_id, log_date=None):
    log_date = log_date or today_str()
    parsed = _check_date(log_date)
    habit = get_habit(user_id, habit_id)          # sekaligus cek kepemilikan
    if habit is None:
        raise ValueError("Kebiasaan tidak ditemukan.")
    if parsed < date.fromisoformat(habit["start_date"]):
        raise ValueError("Tanggal sebelum kebiasaan ini dibuat.")

    conn = get_connection()
    try:
        with conn:
            cursor = conn.execute(
                # INSERT OR IGNORE: jika (habit_id, log_date) sudah ada, dilewati
                "INSERT OR IGNORE INTO habit_logs "
                "(user_id, habit_id, log_date, completed_at) VALUES (?, ?, ?, ?)",
                (user_id, habit_id, log_date,
                 datetime.now().strftime("%Y-%m-%d %H:%M:%S")),   # jam lokal
            )
            baru = cursor.rowcount == 1
            if baru and _earns_points(habit, parsed):
                points_service.award_for_log(conn, user_id, cursor.lastrowid)
            return baru
    finally:
        conn.close()


def uncomplete_habit(user_id, habit_id, log_date=None):
    log_date = log_date or today_str()
    _check_date(log_date)
    conn = get_connection()
    try:
        with conn:
            cursor = conn.execute(
                "DELETE FROM habit_logs WHERE user_id = ? AND habit_id = ? "
                "AND log_date = ?", (user_id, habit_id, log_date),
            )
            return cursor.rowcount == 1
    finally:
        conn.close()


def is_completed(user_id, habit_id, log_date=None):
    log_date = log_date or today_str()
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT 1 FROM habit_logs WHERE user_id = ? AND habit_id = ? "
            "AND log_date = ?", (user_id, habit_id, log_date),
        ).fetchone()
    finally:
        conn.close()
    return row is not None


def get_logged_dates(user_id, habit_id, start=None, end=None):
    sql = "SELECT log_date FROM habit_logs WHERE user_id = ? AND habit_id = ?"
    params = [user_id, habit_id]
    if start:
        sql += " AND log_date >= ?"
        params.append(start)
    if end:
        sql += " AND log_date <= ?"
        params.append(end)
    conn = get_connection()
    try:
        rows = conn.execute(sql, params).fetchall()
    finally:
        conn.close()
    return {r["log_date"] for r in rows}


def weekly_progress(user_id, habit, day=None):
    day = day or date.today()
    monday = _week_start(day)
    done = len(get_logged_dates(
        user_id, habit["id"], monday.isoformat(),
        (monday + timedelta(days=6)).isoformat()))
    return done, habit["weekly_target"]


def _schedule_since(habit):
    return max(habit.get("schedule_since") or habit["start_date"],
               habit["start_date"])


def _day_streaks(user_id, habit, today):
    first_day = date.fromisoformat(_schedule_since(habit))
    done = get_logged_dates(user_id, habit["id"],
                            first_day.isoformat(), today.isoformat())
    current = longest = 0
    day = first_day
    while day <= today:
        if is_scheduled_on(habit, day):
            if day.isoformat() in done:
                current += 1
                longest = max(longest, current)
            elif day != today:       # hari ini belum selesai = belum terlewat
                current = 0
        day += timedelta(days=1)     # hari tak terjadwal dilewati begitu saja
    return current, longest


def _week_streaks(user_id, habit, today):
    target = habit["weekly_target"]
    first_day = date.fromisoformat(_schedule_since(habit))
    done = get_logged_dates(user_id, habit["id"],
                            first_day.isoformat(), today.isoformat())
    this_monday = _week_start(today)
    monday = _week_start(first_day)
    current = longest = 0
    while monday <= this_monday:
        # Minggu pertama bisa belum penuh (kebiasaan dibuat di tengah minggu),
        # jadi target tidak boleh melebihi jumlah hari yang tersedia.
        start = max(monday, first_day)
        available_days = (monday + timedelta(days=6) - start).days + 1
        needed = min(target, available_days)
        count = sum(1 for i in range(7)
                    if (monday + timedelta(days=i)).isoformat() in done)
        if count >= needed:
            current += 1
            longest = max(longest, current)
        elif monday != this_monday:  # minggu berjalan belum selesai = belum gagal
            current = 0
        monday += timedelta(days=7)
    return current, longest


def get_streak(user_id, habit_id, today=None):
    habit = get_habit(user_id, habit_id)
    if habit is None:
        raise ValueError("Kebiasaan tidak ditemukan.")
    today = today or date.today()
    if habit["schedule_type"] == "weekly_target":
        current, longest = _week_streaks(user_id, habit, today)
        unit = "minggu"
    else:
        current, longest = _day_streaks(user_id, habit, today)
        unit = "hari"
    return {"current": current, "longest": longest, "unit": unit}


# ---------- Ringkasan harian & bulanan (My Habits dan Habit Calendar) ----------
def _is_required_on(habit, day):
    if habit["schedule_type"] == "weekly_target":
        return False
    if day < date.fromisoformat(_schedule_since(habit)):
        return False
    return is_scheduled_on(habit, day)

def schedule_since(habit):
    return _schedule_since(habit)
    
def is_required_on(habit, day):
    return _is_required_on(habit, day)
    
def _done_habit_ids(user_id, day_text):
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT habit_id FROM habit_logs WHERE user_id = ? AND log_date = ?",
            (user_id, day_text),
        ).fetchall()
    finally:
        conn.close()
    return {row["habit_id"] for row in rows}


def _day_items(habits, done_ids, day):
    items = []
    for habit in habits:
        required = _is_required_on(habit, day)
        weekly = (habit["schedule_type"] == "weekly_target"
                  and day >= date.fromisoformat(habit["start_date"]))
        done = habit["id"] in done_ids
        if required or weekly or done:
            items.append({"habit": habit, "done": done,
                          "required": required, "weekly": weekly})
    return items


def _count_items(items):
    target = [item for item in items if item["required"]]
    done_count = sum(1 for item in target if item["done"])
    extra_done = sum(1 for item in items if item["done"] and not item["required"])
    return len(target), done_count, extra_done


def _level(total, done, extra):
    if done + extra == 0:
        return "none"
    return "full" if done == total else "partial"


def get_day_summary(user_id, day=None):
    day = day or date.today()
    done_ids = _done_habit_ids(user_id, day.isoformat())
    items = _day_items(get_habits(user_id), done_ids, day)
    total, done_count, extra_done = _count_items(items)
    return {"items": items, "total": total, "done_count": done_count,
            "extra_done": extra_done, "level": _level(total, done_count, extra_done)}


def get_today_summary(user_id, day=None):
    return get_day_summary(user_id, day)


def get_month_overview(user_id, year, month, today=None):
    today = today or date.today()
    last_day = calendar.monthrange(year, month)[1]      # ValueError jika bulan salah
    first, last = date(year, month, 1), date(year, month, last_day)
    habits = get_habits(user_id)

    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT habit_id, log_date FROM habit_logs "
            "WHERE user_id = ? AND log_date BETWEEN ? AND ?",
            (user_id, first.isoformat(), last.isoformat()),
        ).fetchall()
    finally:
        conn.close()
    done_by_day = {}
    for row in rows:
        done_by_day.setdefault(row["log_date"], set()).add(row["habit_id"])

    days = {}
    done_total = target_total = 0
    day = first
    while day <= last:
        key = day.isoformat()
        items = _day_items(habits, done_by_day.get(key, set()), day)
        total, done_count, extra = _count_items(items)
        if total or extra:
            days[key] = {"total": total, "done": done_count, "extra": extra,
                         "level": _level(total, done_count, extra)}
        if day <= today:
            done_total += done_count
            target_total += total
        day += timedelta(days=1)
    return {"days": days, "done_total": done_total, "target_total": target_total}