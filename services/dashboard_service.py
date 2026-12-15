from datetime import datetime, timedelta

from services import (achievement_service, analytics_service, challenge_service,
                      finance_service, habit_service, journal_service,
                      points_service, profile_service)

DAY_FULL = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
MONTH_NAMES = ("Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
               "Agustus", "September", "Oktober", "November", "Desember")
MAX_CHALLENGES_SHOWN = 2
RECENT_ACHIEVEMENTS = 3


def greeting_for(hour):
    if 4 <= hour <= 10:
        return "Selamat pagi"
    if 11 <= hour <= 14:
        return "Selamat siang"
    if 15 <= hour <= 17:
        return "Selamat sore"
    return "Selamat malam"


def format_long_date(day):
    return f"{DAY_FULL[day.weekday()]}, {day.day} {MONTH_NAMES[day.month - 1]} {day.year}"


def _habit_section(user_id, today):
    ringkasan = habit_service.get_day_summary(user_id, today)
    baris = []
    for item in ringkasan["items"]:
        if not (item["required"] or item["weekly"]):
            continue                         # selesai di luar jadwal: tidak masuk daftar
        habit = item["habit"]
        streak = habit_service.get_streak(user_id, habit["id"], today)
        row = {"habit": habit, "done": item["done"], "required": item["required"],
               "weekly": item["weekly"], "streak_current": streak["current"],
               "streak_unit": streak["unit"], "weekly_progress": None}
        if item["weekly"]:
            row["weekly_progress"] = habit_service.weekly_progress(user_id, habit, today)
        baris.append(row)
    baris.sort(key=lambda r: (r["done"], r["weekly"]))   # belum selesai dulu, wajib sebelum mingguan
    total, selesai = ringkasan["total"], ringkasan["done_count"]
    return {"total": total, "done": selesai, "rate": selesai / total if total else None,
            "rows": baris, "habit_count": len(habit_service.get_habits(user_id))}


def _week_section(user_id, today):
    senin = today - timedelta(days=today.weekday())
    deret = {b["date"]: b for b in analytics_service.get_daily_series(user_id, senin, today)}
    hari, total, selesai = [], 0, 0
    for i in range(7):
        tanggal = senin + timedelta(days=i)
        data = deret.get(tanggal)
        hari.append({"date": tanggal, "label": habit_service.DAY_NAMES[i],
                     "total": data["total"] if data else 0,
                     "done": data["done"] if data else 0,
                     "rate": data["rate"] if data else None,
                     "is_today": tanggal == today, "is_future": tanggal > today})
        if data:
            total += data["total"]
            selesai += data["done"]
    return {"days": hari, "total": total, "done": selesai,
            "rate": selesai / total if total else None}


def _challenge_section(user_id, today):
    aktif = [c for c in challenge_service.get_challenges(user_id, today) if c["status"] == "active"]
    ditampilkan = []
    for c in aktif[:MAX_CHALLENGES_SHOWN]:
        ditampilkan.append({
            "id": c["id"], "name": c["program"], "days": c["days"], "done_days": c["total_progress"],
            "today_done": sum(1 for i in c["today_items"] if i["done"]),
            "today_total": len(c["today_items"]),
        })
    return {"shown": ditampilkan, "extra": max(0, len(aktif) - MAX_CHALLENGES_SHOWN),
            "active_count": len(aktif)}


def _finance_section(user_id, today):
    bulan = f"{today.year:04d}-{today.month:02d}"
    saldo = finance_service.get_balance(user_id)["balance"]
    ringkasan = finance_service.get_summary(user_id, bulan)
    return {"balance": saldo, "income": ringkasan["income"],
            "expense": ringkasan["expense"], "net": ringkasan["net"]}


def get_dashboard(user_id, now=None):
    now = now or datetime.now()
    today = now.date()
    return {
        "name": profile_service.get_display_name(user_id),
        "greeting": greeting_for(now.hour),
        "date_text": format_long_date(today),
        "habits": _habit_section(user_id, today),
        "streak": analytics_service.get_overall_streak(user_id, today),
        "level": points_service.get_level_info(user_id),
        "week": _week_section(user_id, today),
        "challenges": _challenge_section(user_id, today),
        "achievements": achievement_service.get_recent_achievements(user_id, RECENT_ACHIEVEMENTS),
        "journal": journal_service.get_summary(user_id, today),
        "finance": _finance_section(user_id, today),
    }
