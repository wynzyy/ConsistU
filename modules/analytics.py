from datetime import date, timedelta

import customtkinter as ctk

from services import analytics_service, session_service
from services.theme_service import BG, SURFACE, TEXT, TEXT_SECONDARY

# Matplotlib diimpor dengan pengaman: jika belum terpasang, halaman lain tetap jalan
try:
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from components import charts
    CHARTS_OK = True
except ImportError:
    CHARTS_OK = False

RANGE_LABELS = {"7 hari": 7, "30 hari": 30, "100 hari": 100}


def percent_text(rate):
    return "—" if rate is None else f"{round(rate * 100)}%"


class AnalyticsFrame(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color=BG)
        self.app = app
        self.user_id = session_service.get_user_id()
        self.days = 30                       # rentang untuk grafik dan peringkat

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(24, 8))
        ctk.CTkLabel(header, text="Analytics", text_color=TEXT,
                     font=ctk.CTkFont(size=28, weight="bold")).pack(side="left")
        pilihan = ctk.CTkSegmentedButton(header, values=list(RANGE_LABELS),
                                         command=self._on_range)
        pilihan.pack(side="right")
        pilihan.set("30 hari")

        self.body = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.body.pack(fill="both", expand=True, padx=20, pady=(0, 16))

        self._render()

    # ---------- Menggambar ulang ----------
    def _on_range(self, label):
        self.days = RANGE_LABELS[label]
        self.after(10, self._render)         # tunda: tombol tidak boleh dihapus saat dijalankan

    def _render(self):
        for widget in self.body.winfo_children():
            widget.destroy()
        hari_ini = date.today()
        ringkasan = analytics_service.get_overview(self.user_id, hari_ini)
        peringkat = analytics_service.get_habit_rates(self.user_id, self.days, hari_ini)

        self._build_cards(ringkasan)
        self._build_insights(peringkat)

        if not CHARTS_OK:
            ctk.CTkLabel(
                self.body, text_color="#DC2626", font=ctk.CTkFont(size=13),
                text="Grafik tidak bisa ditampilkan karena Matplotlib belum terpasang.\n"
                     "Jalankan: pip install matplotlib",
            ).pack(pady=30)
            return
        self._build_charts(hari_ini, peringkat)

    # ---------- Bagian-bagian halaman ----------
    def _build_cards(self, ringkasan):
        baris = ctk.CTkFrame(self.body, fg_color="transparent")
        baris.pack(fill="x")
        for kolom in range(5):
            baris.grid_columnconfigure(kolom, weight=1, uniform="kartu")

        def isi(kolom, judul, nilai, keterangan):
            kartu = ctk.CTkFrame(baris, corner_radius=12, fg_color=SURFACE)
            kartu.grid(row=0, column=kolom, sticky="nsew", padx=5, pady=4)
            ctk.CTkLabel(kartu, text=judul, text_color=TEXT_SECONDARY,
                         font=ctk.CTkFont(size=12)).pack(anchor="w", padx=14, pady=(12, 0))
            ctk.CTkLabel(kartu, text=nilai, text_color=TEXT,
                         font=ctk.CTkFont(size=24, weight="bold")).pack(anchor="w", padx=14)
            ctk.CTkLabel(kartu, text=keterangan, text_color=TEXT_SECONDARY,
                         font=ctk.CTkFont(size=11)).pack(anchor="w", padx=14, pady=(0, 12))

        def target_teks(data):
            return (f"{data['done']} dari {data['total']} target"
                    if data["total"] else "Tidak ada target")

        isi(0, "Hari ini", percent_text(ringkasan["today"]["rate"]), target_teks(ringkasan["today"]))
        isi(1, "Minggu ini", percent_text(ringkasan["week"]["rate"]), target_teks(ringkasan["week"]))
        isi(2, "Bulan ini", percent_text(ringkasan["month"]["rate"]), target_teks(ringkasan["month"]))
        streak = ringkasan["streak"]
        isi(3, "Streak keseluruhan", f"🔥 {streak['current']} hari",
            f"Terpanjang {streak['longest']} hari")
        isi(4, "Total selesai", str(ringkasan["completions_total"]),
            f"{ringkasan['completions_month']} bulan ini")

    def _build_insights(self, peringkat):
        konten = ctk.CTkFrame(self.body, corner_radius=12, fg_color=SURFACE)
        konten.pack(fill="x", padx=5, pady=(8, 4))
        terbaik, terendah = peringkat["most_consistent"], peringkat["lowest"]
        if terbaik is None:
            teks = ["Belum cukup data untuk peringkat. Centang kebiasaanmu beberapa hari dulu."]
        else:
            teks = [f"🏆 Paling konsisten ({self.days} hari terakhir): "
                    f"{terbaik['habit']['name']} ({percent_text(terbaik['rate'])})"]
            if terendah is not None:
                teks.append(f"🎯 Perlu perhatian: {terendah['habit']['name']} "
                            f"({percent_text(terendah['rate'])})")
        for baris in teks:
            ctk.CTkLabel(konten, text=baris, text_color=TEXT,
                         font=ctk.CTkFont(size=13)).pack(anchor="w", padx=16, pady=4)

    def _series(self, hari_ini):
        if self.days == 100:
            minggu = analytics_service.get_weekly_series(self.user_id, 13, hari_ini)
            labels = [f"{m['week_start'].day}/{m['week_start'].month}" for m in minggu]
            return labels, minggu, "per minggu"
        awal = hari_ini - timedelta(days=self.days - 1)
        harian = analytics_service.get_daily_series(self.user_id, awal, hari_ini)
        labels = [f"{b['date'].day}/{b['date'].month}" for b in harian]
        return labels, harian, "per hari"

    def _build_charts(self, hari_ini, peringkat):
        gelap = ctk.get_appearance_mode() == "Dark"
        labels, deret, satuan = self._series(hari_ini)
        rates = [b["rate"] for b in deret]
        totals = [b["total"] for b in deret]
        dones = [b["done"] for b in deret]

        grid = ctk.CTkFrame(self.body, fg_color="transparent")
        grid.pack(fill="x", pady=(4, 0))
        grid.grid_columnconfigure((0, 1), weight=1, uniform="grafik")
        self._chart_card(grid, 0, 0, 1, charts.rate_line_figure(
            labels, rates, gelap, f"Tingkat penyelesaian ({satuan})"))
        self._chart_card(grid, 0, 1, 1, charts.target_vs_done_figure(
            labels, totals, dones, gelap, f"Target vs pencapaian ({satuan})"))
        self._chart_card(grid, 1, 0, 2, charts.habit_rates_figure(
            peringkat["items"], gelap, f"Konsistensi per kebiasaan ({self.days} hari terakhir)"))

    def _chart_card(self, parent, baris, kolom, rentang_kolom, figure):
        kartu = ctk.CTkFrame(parent, corner_radius=12, fg_color=SURFACE)
        kartu.grid(row=baris, column=kolom, columnspan=rentang_kolom,
                   sticky="nsew", padx=5, pady=5)
        canvas = FigureCanvasTkAgg(figure, master=kartu)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=8, pady=8)