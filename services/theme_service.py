import customtkinter as ctk
from database.db import get_connection

VALID_THEMES = ("light", "dark")

BG = ("#F8FAFC", "#0F172A")
SURFACE = ("#FFFFFF", "#1E293B")
TEXT = ("#1E293B", "#F8FAFC")
TEXT_SECONDARY = ("#64748B", "#94A3B8")
PRIMARY = ("#2563EB", "#3B82F6")


def apply_theme(theme):
    if theme not in VALID_THEMES:
        raise ValueError("Tema harus 'light' atau 'dark'.")
    ctk.set_appearance_mode(theme)


def get_user_theme(user_id):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT theme FROM user_settings WHERE user_id = ?", (user_id,)
        ).fetchone()
    finally:
        conn.close()
    return row["theme"] if row else "light"


def set_user_theme(user_id, theme):
    if theme not in VALID_THEMES:
        raise ValueError("Tema harus 'light' atau 'dark'.")
    conn = get_connection()
    try:
        with conn:
            conn.execute(
                "UPDATE user_settings SET theme = ? WHERE user_id = ?",
                (theme, user_id),
            )
    finally:
        conn.close()


def apply_user_theme(user_id):
    apply_theme(get_user_theme(user_id))


# Warna status (dipakai kalender)
SUCCESS = "#059669"    # hijau: semua target selesai
WARNING = "#D97706"    # oranye: sebagian selesai

# Warna per kategori kebiasaan (satu warna yang terbaca di Light dan Dark Mode)
CATEGORY_COLORS = {
    "Education": "#2563EB",
    "Health": "#059669",
    "Productivity": "#D97706",
    "Personal Development": "#7C3AED",
    "Lifestyle": "#DB2777",
    "Other": "#64748B",
}


def category_color(category):
    return CATEGORY_COLORS.get(category, CATEGORY_COLORS["Other"])

# Warna keuangan: pemasukan hijau, pengeluaran merah, dan satu warna per kategori
INCOME_COLOR = "#059669"
EXPENSE_COLOR = "#DC2626"
FINANCE_COLORS = {
    "Uang Saku": "#059669", "Beasiswa": "#0D9488", "Gaji": "#16A34A", "Other Income": "#65A30D",
    "Food": "#D97706", "Transportation": "#2563EB", "Education": "#7C3AED",
    "Entertainment": "#DB2777", "Shopping": "#0891B2", "Other Expenses": "#64748B",
}


def finance_color(category):
    """Warna kategori keuangan. Kategori tak dikenal memakai abu-abu."""
    return FINANCE_COLORS.get(category, "#64748B")