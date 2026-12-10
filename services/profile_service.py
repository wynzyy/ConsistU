from database.db import get_connection
from services import theme_service

GOALS = ["Consistent Learning", "Healthy Lifestyle", "Productivity", "Other"]
TIME_PREFERENCES = ["Pagi", "Siang", "Sore", "Malam"]


def get_display_name(user_id):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT display_name FROM user_profile WHERE user_id = ?",
            (user_id,),
        ).fetchone()
    finally:
        conn.close()
    return row["display_name"] if row else "Pengguna"


def set_display_name(user_id, display_name):
    display_name = display_name.strip()
    if not display_name:
        raise ValueError("Nama tampilan tidak boleh kosong.")

    conn = get_connection()
    try:
        with conn:
            conn.execute(
                "UPDATE user_profile SET display_name = ? WHERE user_id = ?",
                (display_name, user_id),
            )
    finally:
        conn.close()


def get_profile(user_id):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT display_name, status FROM user_profile WHERE user_id = ?",
            (user_id,),
        ).fetchone()
    finally:
        conn.close()
    return dict(row) if row else None


def get_settings(user_id):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT theme, onboarding_completed, daily_habit_target, "
            "goal, time_preference FROM user_settings WHERE user_id = ?",
            (user_id,),
        ).fetchone()
    finally:
        conn.close()
    return dict(row) if row else None


def is_onboarding_completed(user_id):
    settings = get_settings(user_id)
    return bool(settings and settings["onboarding_completed"])


def _validate_and_save(user_id, display_name, status, theme, goal,
                       daily_target, time_preference, finish_onboarding):
    display_name = display_name.strip()
    status = (status or "").strip() or None

    # --- Validasi ---
    if not display_name:
        raise ValueError("Nama tampilan wajib diisi.")
    if theme not in theme_service.VALID_THEMES:
        raise ValueError("Tema harus 'light' atau 'dark'.")
    if goal is not None and goal not in GOALS:
        raise ValueError("Tujuan tidak dikenal.")
    if time_preference is not None and time_preference not in TIME_PREFERENCES:
        raise ValueError("Preferensi waktu tidak dikenal.")
    if not isinstance(daily_target, int) or not 1 <= daily_target <= 20:
        raise ValueError("Target harian harus berupa angka 1 sampai 20.")

    conn = get_connection()
    try:
        with conn:   # kalau error di tengah, semua perubahan dibatalkan
            cursor = conn.execute(
                "UPDATE user_profile SET display_name = ?, status = ? "
                "WHERE user_id = ?",
                (display_name, status, user_id),
            )
            if cursor.rowcount == 0:
                raise ValueError("Akun tidak ditemukan.")
            # MAX(lama, baru): status onboarding hanya bisa naik 0 -> 1,
            # tidak pernah turun kembali ke 0.
            conn.execute(
                "UPDATE user_settings SET theme = ?, goal = ?, "
                "daily_habit_target = ?, time_preference = ?, "
                "onboarding_completed = MAX(onboarding_completed, ?) "
                "WHERE user_id = ?",
                (theme, goal, daily_target, time_preference,
                 int(finish_onboarding), user_id),
            )
    finally:
        conn.close()


def save_onboarding(user_id, display_name, status, theme,
                    goal, daily_target, time_preference):
    _validate_and_save(user_id, display_name, status, theme, goal,
                       daily_target, time_preference, finish_onboarding=True)


def save_settings(user_id, display_name, status,
                  goal, daily_target, time_preference):
    theme = theme_service.get_user_theme(user_id)
    _validate_and_save(user_id, display_name, status, theme, goal,
                       daily_target, time_preference, finish_onboarding=False)