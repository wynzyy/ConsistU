import traceback
import customtkinter as ctk

from components.dialogs import ConfirmDialog, DANGER
from components.sidebar import Sidebar
from modules.dashboard import DashboardFrame
from modules.settings import SettingsFrame
from services.theme_service import BG, TEXT, TEXT_SECONDARY
from modules.habit import HabitsFrame
from modules.calendar import CalendarFrame
from modules.achievements import AchievementsFrame
from modules.challenges import ChallengesFrame
from modules.analytics import AnalyticsFrame
from modules.journal import JournalFrame
from modules.finance import FinanceFrame

# Daftar halaman yang sudah tersedia. Halaman baru cukup ditambahkan di sini.
PAGES = {
    "dashboard": DashboardFrame,
    "habits": HabitsFrame,
    "calendar": CalendarFrame,
    "challenges": ChallengesFrame,
    "analytics": AnalyticsFrame,
    "achievements": AchievementsFrame,
    "journal": JournalFrame,
    "finance": FinanceFrame,
    "settings": SettingsFrame,
}


class MainLayout(ctk.CTkFrame):
    def __init__(self, parent, app, page="dashboard"):
        super().__init__(parent, fg_color=BG)
        self.app = app

        self.sidebar = Sidebar(
            self, available_pages=set(PAGES),
            on_select=self.show_page, on_logout=self._confirm_logout,
        )
        self.sidebar.pack(side="left", fill="y")

        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.pack(side="left", fill="both", expand=True)

        self.page_frame = None
        self.app.navigate = self.show_page    # dipakai tombol pintasan di dashboard
        self.show_page(page)
        

    def show_page(self, name):
        sebelum = set(self.content.winfo_children())
        try:
            baru = PAGES[name](self.content, self.app)
        except Exception as error:
            traceback.print_exc()
            for widget in self.content.winfo_children():     # buang sisa widget setengah jadi
                if widget not in sebelum:
                    widget.destroy()
            baru = self._build_error_panel(error)
        if self.page_frame is not None:
            self.page_frame.destroy()            # hapus halaman lama
        self.page_frame = baru
        self.page_frame.pack(fill="both", expand=True)
        self.sidebar.set_active(name)

    def _build_error_panel(self, error):
        """Panel pengganti saat sebuah halaman gagal dimuat."""
        panel = ctk.CTkFrame(self.content, fg_color="transparent")
        ctk.CTkLabel(
            panel, text="Halaman gagal dimuat", text_color=TEXT,
            font=ctk.CTkFont(size=24, weight="bold"),
        ).pack(anchor="w", padx=40, pady=(60, 6))
        ctk.CTkLabel(
            panel, text=f"{type(error).__name__}: {error}", text_color=DANGER,
            wraplength=700, justify="left", font=ctk.CTkFont(size=14),
        ).pack(anchor="w", padx=40)
        ctk.CTkLabel(
            panel, text_color=TEXT_SECONDARY, wraplength=700, justify="left",
            font=ctk.CTkFont(size=13),
            text="Detail lengkap dicetak di terminal tempat aplikasi dijalankan. "
                 "Datamu tidak terpengaruh. Kamu bisa membuka halaman lain.",
        ).pack(anchor="w", padx=40, pady=(10, 0))
        return panel
        
    def _confirm_logout(self):
        ConfirmDialog(
            self, title="Keluar",
            message="Apakah kamu yakin ingin keluar dari ConsistU?",
            confirm_text="Ya, Keluar",
            on_confirm=self.app.logout,
        )