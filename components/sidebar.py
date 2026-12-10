import customtkinter as ctk

from services.theme_service import PRIMARY, SURFACE, TEXT, TEXT_SECONDARY

# (kunci halaman, nama menu, ikon) sesuai urutan di dokumen acuan
MENU = [
    ("dashboard", "Dashboard", "🏠"),
    ("habits", "My Habits", "✅"),
    ("calendar", "Habit Calendar", "📅"),
    ("challenges", "Challenges", "🏆"),
    ("analytics", "Analytics", "📊"),
    ("achievements", "Achievements", "🏅"),
    ("journal", "Daily Journal", "📓"),
    ("finance", "Financial Tracker", "💰"),
    ("settings", "Settings", "⚙️"),
]
HOVER = ("#E2E8F0", "#334155")

class Sidebar(ctk.CTkFrame):
    def __init__(self, parent, available_pages, on_select, on_logout):
        super().__init__(parent, width=220, corner_radius=0, fg_color=SURFACE)
        self.pack_propagate(False)       # lebar tetap 220
        self.buttons = {}

        ctk.CTkLabel(
            self, text="ConsistU",
            font=ctk.CTkFont(size=24, weight="bold"), text_color=PRIMARY,
        ).pack(padx=20, pady=(24, 20), anchor="w")

        for key, label, icon in MENU:
            button = ctk.CTkButton(
                self, text=f"{icon}   {label}", anchor="w", height=38,
                corner_radius=8, fg_color="transparent", text_color=TEXT,
                text_color_disabled=TEXT_SECONDARY, hover_color=HOVER,
                # key=key: menyimpan nilai key SAAT INI untuk tiap tombol
                command=lambda key=key: on_select(key),
            )
            button.pack(fill="x", padx=12, pady=2)
            if key not in available_pages:
                button.configure(state="disabled")
            self.buttons[key] = button

        # Tombol logout di dasar sidebar
        ctk.CTkButton(
            self, text="🚪   Logout", anchor="w", height=38, corner_radius=8,
            fg_color="transparent", text_color=TEXT, hover_color=HOVER,
            command=on_logout,
        ).pack(side="bottom", fill="x", padx=12, pady=(0, 20))

    def set_active(self, active_key):
        for key, button in self.buttons.items():
            if key == active_key:
                button.configure(fg_color=PRIMARY, text_color="white")
            else:
                button.configure(fg_color="transparent", text_color=TEXT)