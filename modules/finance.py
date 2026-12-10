from datetime import date

import customtkinter as ctk

from components.dialogs import ConfirmDialog, DANGER
from components.transaction_form import TransactionDialog
from services import finance_service, session_service
from services.finance_service import format_rupiah
from services.theme_service import (BG, EXPENSE_COLOR, INCOME_COLOR, SURFACE, TEXT,
                                    TEXT_SECONDARY, finance_color)

# Matplotlib diimpor dengan pengaman: jika belum terpasang, halaman lain tetap jalan
try:
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from components import charts
    CHARTS_OK = True
except ImportError:
    CHARTS_OK = False

MONTH_NAMES = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
               "Agustus", "September", "Oktober", "November", "Desember"]
MONTH_SHORT = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
ALL_TYPES = "Semua jenis"
ALL_CATEGORIES = "Semua kategori"
TYPE_FILTER = {ALL_TYPES: None, "Pemasukan": "income", "Pengeluaran": "expense"}
HOVER = ("#E2E8F0", "#334155")


def current_month():
    hari_ini = date.today()
    return f"{hari_ini.year:04d}-{hari_ini.month:02d}"


def month_label(month):
    if month is None:
        return "Semua waktu"
    return f"{MONTH_NAMES[int(month[5:]) - 1]} {month[:4]}"


def short_date(iso):
    tahun, bulan, hari = iso.split("-")
    return f"{int(hari)} {MONTH_SHORT[int(bulan) - 1]} {tahun}"


class FinanceFrame(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color=BG)
        self.app = app
        self.user_id = session_service.get_user_id()
        self.month = current_month()                 # 'YYYY-MM' atau None (semua waktu)
        self.tab = "Transaksi"
        self.type_var = ctk.StringVar(value=ALL_TYPES)
        self.category_var = ctk.StringVar(value=ALL_CATEGORIES)

        # ----- Judul + tombol catat -----
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(24, 8))
        ctk.CTkLabel(header, text="Financial Tracker", text_color=TEXT,
                     font=ctk.CTkFont(size=28, weight="bold")).pack(side="left")
        ctk.CTkButton(header, text="+ Catat Transaksi", width=160,
                      command=self._open_form).pack(side="right")

        # ----- Kartu ringkasan -----
        self.cards_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.cards_frame.pack(fill="x", padx=25)

        # ----- Baris periode (bulan) dan tab -----
        kontrol = ctk.CTkFrame(self, fg_color="transparent")
        kontrol.pack(fill="x", padx=30, pady=(10, 6))
        self.prev_button = ctk.CTkButton(kontrol, text="◀", width=36, fg_color="transparent",
                                         text_color=TEXT, hover_color=HOVER,
                                         command=lambda: self._change_month(-1))
        self.prev_button.pack(side="left")
        self.period_label = ctk.CTkLabel(kontrol, text="", text_color=TEXT, width=150,
                                         font=ctk.CTkFont(size=16, weight="bold"))
        self.period_label.pack(side="left")
        self.next_button = ctk.CTkButton(kontrol, text="▶", width=36, fg_color="transparent",
                                         text_color=TEXT, hover_color=HOVER,
                                         command=lambda: self._change_month(1))
        self.next_button.pack(side="left")
        self.all_time_button = ctk.CTkButton(
            kontrol, text="Semua waktu", width=110, height=28, fg_color="transparent",
            border_width=1, text_color=TEXT, hover_color=HOVER, command=self._toggle_all_time)
        self.all_time_button.pack(side="left", padx=12)
        tab_button = ctk.CTkSegmentedButton(kontrol, values=["Transaksi", "Grafik"],
                                            command=self._on_tab)
        tab_button.pack(side="right")
        tab_button.set(self.tab)

        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.pack(fill="both", expand=True, padx=25, pady=(0, 20))

        self._render()

    # =====================================================================
    # Menggambar ulang
    # =====================================================================
    def _render(self):
        """Membaca ulang semua data dari database lalu menggambar kartu dan isi tab."""
        self._render_cards()
        self._update_period_controls()
        self._render_tab()

    def _render_cards(self):
        for widget in self.cards_frame.winfo_children():
            widget.destroy()
        saldo = finance_service.get_balance(self.user_id)["balance"]
        ringkasan = finance_service.get_summary(self.user_id, self.month)
        periode = month_label(self.month)
        for kolom in range(4):
            self.cards_frame.grid_columnconfigure(kolom, weight=1, uniform="kartu")

        def isi(kolom, judul, nilai, warna, keterangan):
            kartu = ctk.CTkFrame(self.cards_frame, corner_radius=12, fg_color=SURFACE)
            kartu.grid(row=0, column=kolom, sticky="nsew", padx=5, pady=4)
            ctk.CTkLabel(kartu, text=judul, text_color=TEXT_SECONDARY,
                         font=ctk.CTkFont(size=12)).pack(anchor="w", padx=14, pady=(12, 0))
            ctk.CTkLabel(kartu, text=nilai, text_color=warna,
                         font=ctk.CTkFont(size=20, weight="bold")).pack(anchor="w", padx=14)
            ctk.CTkLabel(kartu, text=keterangan, text_color=TEXT_SECONDARY,
                         font=ctk.CTkFont(size=11)).pack(anchor="w", padx=14, pady=(0, 12))

        isi(0, "Saldo", format_rupiah(saldo), EXPENSE_COLOR if saldo < 0 else TEXT, "Semua waktu")
        isi(1, "Pemasukan", format_rupiah(ringkasan["income"]), INCOME_COLOR, periode)
        isi(2, "Pengeluaran", format_rupiah(ringkasan["expense"]), EXPENSE_COLOR, periode)
        selisih = ringkasan["net"]
        isi(3, "Selisih", format_rupiah(selisih),
            EXPENSE_COLOR if selisih < 0 else (INCOME_COLOR if selisih > 0 else TEXT), periode)

    def _update_period_controls(self):
        self.period_label.configure(text=month_label(self.month))
        semua_waktu = self.month is None
        self.prev_button.configure(state="disabled" if semua_waktu else "normal")
        self.next_button.configure(
            state="disabled" if semua_waktu or self.month >= current_month() else "normal")
        self.all_time_button.configure(text="Per bulan" if semua_waktu else "Semua waktu")

    def _render_tab(self):
        for widget in self.content.winfo_children():
            widget.destroy()
        if self.tab == "Transaksi":
            self._build_transactions_tab()
        else:
            self._build_charts_tab()

    # =====================================================================
    # Tab Transaksi
    # =====================================================================
    def _category_choices(self):
        jenis = TYPE_FILTER[self.type_var.get()]
        if jenis is None:
            daftar = finance_service.INCOME_CATEGORIES + finance_service.EXPENSE_CATEGORIES
        else:
            daftar = finance_service.CATEGORIES[jenis]
        return [ALL_CATEGORIES] + list(daftar)

    def _build_transactions_tab(self):
        filter_row = ctk.CTkFrame(self.content, fg_color="transparent")
        filter_row.pack(fill="x", pady=(0, 6))
        ctk.CTkOptionMenu(filter_row, values=list(TYPE_FILTER), variable=self.type_var,
                          width=140, command=self._on_type_filter).pack(side="left", padx=(5, 8))
        self.category_menu = ctk.CTkOptionMenu(
            filter_row, values=self._category_choices(), variable=self.category_var,
            width=180, command=lambda _nilai: self._refresh_list())
        self.category_menu.pack(side="left")
        self.info_label = ctk.CTkLabel(filter_row, text="", text_color=TEXT_SECONDARY,
                                       font=ctk.CTkFont(size=12))
        self.info_label.pack(side="left", padx=12)

        self.list_frame = ctk.CTkScrollableFrame(self.content, fg_color="transparent")
        self.list_frame.pack(fill="both", expand=True)
        self._refresh_list()

    def _on_type_filter(self, _nilai):
        pilihan = self._category_choices()
        self.category_menu.configure(values=pilihan)
        if self.category_var.get() not in pilihan:
            self.category_var.set(ALL_CATEGORIES)
        self._refresh_list()

    def _refresh_list(self):
        for widget in self.list_frame.winfo_children():
            widget.destroy()
        jenis = TYPE_FILTER[self.type_var.get()]
        kategori = None if self.category_var.get() == ALL_CATEGORIES else self.category_var.get()
        hasil = finance_service.list_transactions(self.user_id, self.month, jenis, kategori)
        daftar, total = hasil["transactions"], hasil["total"]

        ringkas = (f"{total} transaksi  ·  Masuk {format_rupiah(hasil['income_total'])}"
                   f"  ·  Keluar {format_rupiah(hasil['expense_total'])}")
        if total > len(daftar):
            ringkas = f"Menampilkan {len(daftar)} dari {ringkas}"
        self.info_label.configure(text=ringkas)

        if not daftar:
            ada_penyaring = jenis is not None or kategori is not None
            teks = ("Tidak ada transaksi yang cocok dengan filter." if ada_penyaring else
                    "Belum ada transaksi pada periode ini.\nKlik \"+ Catat Transaksi\" untuk memulai.")
            ctk.CTkLabel(self.list_frame, text=teks, text_color=TEXT_SECONDARY,
                         font=ctk.CTkFont(size=13)).pack(pady=40)
            return
        for transaksi in daftar:
            self._build_row(transaksi)

    def _build_row(self, tx):
        warna = finance_color(tx["category"])
        pemasukan = tx["tx_type"] == "income"

        kartu = ctk.CTkFrame(self.list_frame, corner_radius=10, fg_color=SURFACE)
        kartu.pack(fill="x", padx=5, pady=4)
        kartu.grid_columnconfigure(1, weight=1)

        # Garis warna kategori. height=10 WAJIB kecil (tinggi bawaan CTkFrame = 200)
        ctk.CTkFrame(kartu, width=5, height=10, corner_radius=3, fg_color=warna).grid(
            row=0, column=0, sticky="ns", padx=(8, 0), pady=8)

        info = ctk.CTkFrame(kartu, fg_color="transparent")
        info.grid(row=0, column=1, sticky="w", padx=10, pady=8)
        baris_atas = ctk.CTkFrame(info, fg_color="transparent")
        baris_atas.pack(anchor="w")
        ctk.CTkLabel(baris_atas, text=f" {tx['category']} ", fg_color=warna, text_color="white",
                     corner_radius=8, height=20, font=ctk.CTkFont(size=11, weight="bold")
                     ).pack(side="left")
        ctk.CTkLabel(baris_atas, text=short_date(tx["tx_date"]), text_color=TEXT_SECONDARY,
                     font=ctk.CTkFont(size=11)).pack(side="left", padx=8)
        if tx["description"]:
            ctk.CTkLabel(info, text=tx["description"], text_color=TEXT, wraplength=230,
                         justify="left", font=ctk.CTkFont(size=12)).pack(anchor="w", pady=(2, 0))

        tanda = "+ " if pemasukan else "- "
        ctk.CTkLabel(kartu, text=tanda + format_rupiah(tx["amount"]),
                     text_color=INCOME_COLOR if pemasukan else EXPENSE_COLOR,
                     font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=2, padx=10)

        tombol = ctk.CTkFrame(kartu, fg_color="transparent")
        tombol.grid(row=0, column=3, padx=(0, 12))
        ctk.CTkButton(tombol, text="Ubah", width=54, height=26, fg_color="transparent",
                      border_width=1, text_color=TEXT, hover_color=HOVER, font=ctk.CTkFont(size=12),
                      command=lambda t=tx: self._open_form(t)).pack(side="left", padx=(0, 5))
        ctk.CTkButton(tombol, text="Hapus", width=54, height=26, fg_color="transparent",
                      border_width=1, border_color=DANGER, text_color=DANGER, hover_color=HOVER,
                      font=ctk.CTkFont(size=12),
                      command=lambda t=tx: self._ask_delete(t)).pack(side="left")

    # =====================================================================
    # Tab Grafik
    # =====================================================================
    def _build_charts_tab(self):
        if not CHARTS_OK:
            ctk.CTkLabel(
                self.content, text_color="#DC2626", font=ctk.CTkFont(size=13),
                text="Grafik tidak bisa ditampilkan karena Matplotlib belum terpasang.\n"
                     "Jalankan: pip install matplotlib",
            ).pack(pady=30)
            return
        gelap = ctk.get_appearance_mode() == "Dark"
        seri = finance_service.get_monthly_series(self.user_id, 6)
        labels = [f"{MONTH_SHORT[int(s['month'][5:]) - 1]} {s['month'][2:4]}" for s in seri]
        ringkasan = finance_service.get_summary(self.user_id, self.month)

        area = ctk.CTkScrollableFrame(self.content, fg_color="transparent")
        area.pack(fill="both", expand=True)
        self._chart_card(area, charts.income_expense_figure(
            labels, [s["income"] for s in seri], [s["expense"] for s in seri], gelap,
            "Pemasukan vs pengeluaran (6 bulan terakhir)"))
        self._chart_card(area, charts.expense_categories_figure(
            ringkasan["expense_by_category"], gelap,
            f"Pengeluaran per kategori ({month_label(self.month)})"))

    def _chart_card(self, parent, figure):
        kartu = ctk.CTkFrame(parent, corner_radius=12, fg_color=SURFACE)
        kartu.pack(fill="x", padx=5, pady=5)
        canvas = FigureCanvasTkAgg(figure, master=kartu)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=8, pady=8)

    # =====================================================================
    # Aksi
    # =====================================================================
    def _on_tab(self, nama):
        self.tab = nama
        self.after(10, self._render_tab)       # tunda: tombol tab tidak boleh dihapus saat dijalankan

    def _change_month(self, arah):
        if self.month is None:
            return
        tahun, bulan = int(self.month[:4]), int(self.month[5:])
        bulan += arah
        if bulan < 1:
            tahun, bulan = tahun - 1, 12
        elif bulan > 12:
            tahun, bulan = tahun + 1, 1
        baru = f"{tahun:04d}-{bulan:02d}"
        if baru > current_month():
            return                              # tidak ada transaksi di bulan yang belum tiba
        self.month = baru
        self.after(10, self._render)

    def _toggle_all_time(self):
        self.month = current_month() if self.month is None else None
        self.after(10, self._render)

    def _open_form(self, transaksi=None):
        TransactionDialog(self, self.user_id, on_saved=self._render, transaction=transaksi)

    def _ask_delete(self, tx):
        ConfirmDialog(
            self, title="Hapus Transaksi",
            message=f"Transaksi {tx['category']} sebesar {format_rupiah(tx['amount'])} "
                    f"({short_date(tx['tx_date'])}) akan dihapus permanen. Lanjutkan?",
            confirm_text="Ya, Hapus", danger=True,
            on_confirm=lambda tx_id=tx["id"]: self._delete(tx_id),
        )

    def _delete(self, tx_id):
        try:
            finance_service.delete_transaction(self.user_id, tx_id)
        except ValueError:
            pass                                # sudah tidak ada: cukup muat ulang tampilan
        self._render()