import calendar as cal
from datetime import date

import customtkinter as ctk

from components.cards import category_chip
from services import habit_service, session_service
from services.theme_service import (BG, PRIMARY, SUCCESS, SURFACE, TEXT,
                                    TEXT_SECONDARY, WARNING, category_color)

MONTH_NAMES = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
               "Agustus", "September", "Oktober", "November", "Desember"]
DAY_FULL = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
LEVEL_COLORS = {"full": SUCCESS, "partial": WARNING}   # none = tanpa warna
HOVER = ("#E2E8F0", "#334155")


class CalendarFrame(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color=BG)
        self.app = app
        self.user_id = session_service.get_user_id()

        hari_ini = date.today()
        self.year, self.month = hari_ini.year, hari_ini.month
        self.selected = hari_ini            # tanggal yang sedang dipilih

        ctk.CTkLabel(self, text="Habit Calendar", text_color=TEXT,
                     font=ctk.CTkFont(size=28, weight="bold")
                     ).pack(anchor="w", padx=30, pady=(24, 8))

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=30, pady=(0, 24))
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        self.calendar_card = ctk.CTkFrame(body, corner_radius=12, fg_color=SURFACE)
        self.calendar_card.grid(row=0, column=0, sticky="n", padx=(0, 16))
        self.detail_card = ctk.CTkFrame(body, corner_radius=12, fg_color=SURFACE)
        self.detail_card.grid(row=0, column=1, sticky="nsew")

        self._render()

    # ---------- Menggambar ulang ----------
    def _render(self):
        overview = habit_service.get_month_overview(self.user_id, self.year, self.month)
        self._draw_calendar(overview)
        self._draw_detail()

    def _draw_calendar(self, overview):
        for widget in self.calendar_card.winfo_children():
            widget.destroy()
        hari_ini = date.today()

        # Baris navigasi: bulan sebelumnya, nama bulan, bulan berikutnya
        nav = ctk.CTkFrame(self.calendar_card, fg_color="transparent")
        nav.pack(fill="x", padx=16, pady=(16, 8))
        ctk.CTkButton(nav, text="◀", width=36, fg_color="transparent", text_color=TEXT,
                      hover_color=HOVER, command=lambda: self._change_month(-1)
                      ).pack(side="left")
        ctk.CTkButton(nav, text="▶", width=36, fg_color="transparent", text_color=TEXT,
                      hover_color=HOVER, command=lambda: self._change_month(1)
                      ).pack(side="right")
        ctk.CTkLabel(nav, text=f"{MONTH_NAMES[self.month - 1]} {self.year}",
                     text_color=TEXT, font=ctk.CTkFont(size=18, weight="bold")
                     ).pack(side="left", expand=True)

        # Grid tanggal
        grid = ctk.CTkFrame(self.calendar_card, fg_color="transparent")
        grid.pack(padx=16)
        for kolom, nama in enumerate(habit_service.DAY_NAMES):
            ctk.CTkLabel(grid, text=nama, text_color=TEXT_SECONDARY,
                         font=ctk.CTkFont(size=12), width=54
                         ).grid(row=0, column=kolom, pady=(0, 4))

        for baris, minggu in enumerate(cal.monthcalendar(self.year, self.month), start=1):
            for kolom, angka in enumerate(minggu):
                if angka == 0:
                    continue                      # sel kosong di luar bulan ini
                tanggal = date(self.year, self.month, angka)
                data = overview["days"].get(tanggal.isoformat())
                warna = LEVEL_COLORS.get(data["level"]) if data else None
                if tanggal == self.selected:
                    tebal_garis = 3
                elif tanggal == hari_ini:
                    tebal_garis = 1
                else:
                    tebal_garis = 0
                ctk.CTkButton(
                    grid, text=str(angka), width=54, height=44, corner_radius=10,
                    fg_color=warna or "transparent", hover_color=warna or HOVER,
                    text_color="white" if warna else TEXT,
                    border_width=tebal_garis, border_color=PRIMARY,
                    command=lambda t=tanggal: self._select(t),
                ).grid(row=baris, column=kolom, padx=2, pady=2)

        # Keterangan warna
        legenda = ctk.CTkFrame(self.calendar_card, fg_color="transparent")
        legenda.pack(fill="x", padx=16, pady=(10, 0))
        for teks, warna in (("Semua selesai", SUCCESS), ("Sebagian", WARNING)):
            ctk.CTkFrame(legenda, width=12, height=12, corner_radius=3,
                         fg_color=warna).pack(side="left", padx=(0, 4))
            ctk.CTkLabel(legenda, text=teks, text_color=TEXT_SECONDARY,
                         font=ctk.CTkFont(size=12)).pack(side="left", padx=(0, 12))

        # Tingkat penyelesaian bulan ini (sampai hari ini)
        total, selesai = overview["target_total"], overview["done_total"]
        if total:
            teks = (f"Bulan ini: {selesai} dari {total} target harian selesai "
                    f"({round(selesai / total * 100)}%)")
        else:
            teks = "Belum ada target harian bulan ini"
        ctk.CTkLabel(self.calendar_card, text=teks, text_color=TEXT_SECONDARY,
                     font=ctk.CTkFont(size=12)).pack(anchor="w", padx=16, pady=(8, 16))

    def _draw_detail(self):
        for widget in self.detail_card.winfo_children():
            widget.destroy()
        tanggal = self.selected
        ringkasan = habit_service.get_day_summary(self.user_id, tanggal)

        judul = (f"{DAY_FULL[tanggal.weekday()]}, {tanggal.day} "
                 f"{MONTH_NAMES[tanggal.month - 1]} {tanggal.year}")
        ctk.CTkLabel(self.detail_card, text=judul, text_color=TEXT,
                     font=ctk.CTkFont(size=18, weight="bold")
                     ).pack(anchor="w", padx=20, pady=(18, 4))

        total, selesai = ringkasan["total"], ringkasan["done_count"]
        if total:
            teks = f"{selesai} dari {total} kebiasaan selesai ({round(selesai / total * 100)}%)"
        else:
            teks = "Tidak ada kebiasaan wajib pada tanggal ini"
        ctk.CTkLabel(self.detail_card, text=teks, text_color=TEXT_SECONDARY,
                     font=ctk.CTkFont(size=13)).pack(anchor="w", padx=20)
        bar = ctk.CTkProgressBar(self.detail_card, height=8)
        bar.pack(fill="x", padx=20, pady=(6, 10))
        bar.set(selesai / total if total else 0)

        if tanggal > date.today():
            ctk.CTkLabel(self.detail_card, text="Tanggal ini belum tiba.",
                         text_color=TEXT_SECONDARY, font=ctk.CTkFont(size=12)
                         ).pack(anchor="w", padx=20)

        if not ringkasan["items"]:
            ctk.CTkLabel(self.detail_card, text="Belum ada kebiasaan pada tanggal ini.",
                         text_color=TEXT_SECONDARY, font=ctk.CTkFont(size=13)
                         ).pack(anchor="w", padx=20, pady=20)
            return

        for item in ringkasan["items"]:
            habit = item["habit"]
            baris = ctk.CTkFrame(self.detail_card, corner_radius=10, fg_color="transparent")
            baris.pack(fill="x", padx=14, pady=2)
            ctk.CTkFrame(baris, width=5, height=28, corner_radius=2,
                         fg_color=category_color(habit["category"])
                         ).pack(side="left", padx=(6, 8))
            tanda = "✓" if item["done"] else "○"
            ctk.CTkLabel(baris, text=f"{tanda}  {habit['name']}", text_color=TEXT,
                         font=ctk.CTkFont(size=14, weight="bold" if item["done"] else "normal")
                         ).pack(side="left")
            if item["weekly"]:
                catatan = "Target mingguan"
            elif not item["required"]:
                catatan = "Di luar jadwal"
            else:
                catatan = ""
            if catatan:
                ctk.CTkLabel(baris, text=catatan, text_color=TEXT_SECONDARY,
                             font=ctk.CTkFont(size=11)).pack(side="right", padx=8)
            category_chip(baris, habit["category"]).pack(side="right")

        ctk.CTkLabel(self.detail_card,
                     text="Untuk mencentang kebiasaan, buka halaman My Habits.",
                     text_color=TEXT_SECONDARY, font=ctk.CTkFont(size=11)
                     ).pack(anchor="w", padx=20, pady=(14, 16))

    # ---------- Aksi ----------
    def _change_month(self, arah):
        bulan = self.month + arah
        tahun = self.year
        if bulan < 1:
            bulan, tahun = 12, tahun - 1
        elif bulan > 12:
            bulan, tahun = 1, tahun + 1
        self.year, self.month = tahun, bulan
        self.after(10, self._render)     # tunda: tombol tidak boleh dihapus saat dijalankan

    def _select(self, tanggal):
        self.selected = tanggal
        self.after(10, self._render)