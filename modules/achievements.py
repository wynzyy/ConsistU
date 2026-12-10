import customtkinter as ctk

from services import achievement_service, points_service, session_service
from services.theme_service import (BG, PRIMARY, SUCCESS, SURFACE, TEXT,
                                    TEXT_SECONDARY)

ICONS = {
    "getting_started": "🌱", "first_week": "📅", "early_bird": "🌅",
    "goal_crusher": "🎯", "dedicated_learner": "📚",
    "consistency_builder": "🏗️", "consistency_master": "👑",
}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
          "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
LOCKED_BORDER = ("#CBD5E1", "#334155")      # garis kartu lencana yang masih terkunci


def format_tanggal(earned_at):
    """'2026-12-08 14:03:22' -> '8 Des 2026'."""
    tahun, bulan, hari = earned_at[:10].split("-")
    return f"{int(hari)} {MONTHS[int(bulan) - 1]} {tahun}"


class AchievementsFrame(ctk.CTkScrollableFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color=BG)
        self.app = app
        self.user_id = session_service.get_user_id()

        daftar = achievement_service.get_all_achievements(self.user_id)
        diperoleh = sum(1 for item in daftar if item["earned_at"])
        info = points_service.get_level_info(self.user_id)

        ctk.CTkLabel(
            self, text="Achievements", text_color=TEXT,
            font=ctk.CTkFont(size=28, weight="bold"),
        ).pack(anchor="w", padx=30, pady=(24, 4))
        ctk.CTkLabel(
            self, text_color=TEXT_SECONDARY, font=ctk.CTkFont(size=14),
            text=f"{diperoleh} dari {len(daftar)} lencana diperoleh   •   "
                 f"Level {info['level']}   •   {info['total']} poin",
        ).pack(anchor="w", padx=30)

        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.pack(fill="x", padx=24, pady=10)
        grid.grid_columnconfigure((0, 1), weight=1, uniform="kolom")
        for i, item in enumerate(daftar):
            self._build_card(grid, item).grid(
                row=i // 2, column=i % 2, padx=6, pady=6, sticky="nsew")

    def _build_card(self, parent, item):
        earned = item["earned_at"] is not None
        card = ctk.CTkFrame(
            parent, corner_radius=12, fg_color=SURFACE, border_width=2,
            border_color=PRIMARY if earned else LOCKED_BORDER)
        warna = TEXT if earned else TEXT_SECONDARY

        atas = ctk.CTkFrame(card, fg_color="transparent")
        atas.pack(fill="x", padx=18, pady=(16, 2))
        ctk.CTkLabel(
            atas, text=ICONS.get(item["code"], "🏅") if earned else "🔒",
            font=ctk.CTkFont(size=30),
        ).pack(side="left")
        ctk.CTkLabel(
            atas, text=item["name"], text_color=warna,
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(side="left", padx=10)

        ctk.CTkLabel(
            card, text=item["description"], text_color=TEXT_SECONDARY,
            wraplength=330, justify="left", font=ctk.CTkFont(size=13),
        ).pack(anchor="w", padx=18)
        ctk.CTkLabel(
            card, text=f"Kriteria: {item['criteria']}", text_color=warna,
            wraplength=330, justify="left", font=ctk.CTkFont(size=12),
        ).pack(anchor="w", padx=18, pady=(4, 8))

        if earned:
            teks = (f"✅ Diperoleh {format_tanggal(item['earned_at'])}"
                    f"   •   +{item['bonus_points']} poin")
            ctk.CTkLabel(
                card, text=teks, text_color=SUCCESS,
                font=ctk.CTkFont(size=12, weight="bold"),
            ).pack(anchor="w", padx=18, pady=(0, 16))
        elif item["progress"] is not None:           # lencana kebiasaan: ada progres
            bar = ctk.CTkProgressBar(card, height=8)
            bar.set(item["progress"] / item["target"])
            bar.pack(fill="x", padx=18)
            ctk.CTkLabel(
                card, text_color=TEXT_SECONDARY, font=ctk.CTkFont(size=12),
                text=f"{item['progress']} / {item['target']}   •   "
                     f"bonus +{item['bonus_points']} poin",
            ).pack(anchor="w", padx=18, pady=(4, 16))
        else:                                        # lencana tantangan
            ctk.CTkLabel(
                card, text_color=TEXT_SECONDARY, font=ctk.CTkFont(size=12),
                text=f"Selesaikan tantangannya di menu Challenges   •   "
                     f"bonus +{item['bonus_points']} poin",
            ).pack(anchor="w", padx=18, pady=(0, 16))
        return card