import customtkinter as ctk

from components.cards import category_chip
from components.dialogs import InfoDialog
from components.navbar import ThemeSwitch
from services import (challenge_service, dashboard_service, progress_service,
                      session_service)
from services.finance_service import format_rupiah
from services.theme_service import (BG, EXPENSE_COLOR, INCOME_COLOR, PRIMARY, SUCCESS,
                                    SURFACE, TEXT, TEXT_SECONDARY, WARNING, category_color)

MONTH_SHORT = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def short_date(iso):
    """'2026-12-09' atau '2026-12-09 14:05:00' -> '9 Des 2026'."""
    tahun, bulan, hari = iso[:10].split("-")
    return f"{int(hari)} {MONTH_SHORT[int(bulan) - 1]} {tahun}"


def bar_color(rate):
    """Warna batang mingguan: hijau penuh, biru cukup, oranye kurang."""
    if rate >= 1:
        return SUCCESS
    return PRIMARY if rate >= 0.5 else WARNING


class DashboardFrame(ctk.CTkScrollableFrame):
    """Dashboard: halaman utama. Hanya menggambar data dari dashboard_service."""

    def __init__(self, parent, app):
        super().__init__(parent, fg_color=BG)
        self.app = app
        self.user_id = session_service.get_user_id()

        # Perbarui status tantangan dulu (bisa menemukan yang gagal/selesai), seperti halaman Challenges
        kejadian = challenge_service.sync_challenges(self.user_id)
        self._render()
        if kejadian:
            self.after(200, lambda: InfoDialog(
                self, title="Kabar tantangan",
                message="\n".join(challenge_service.event_lines(kejadian))))

    # =====================================================================
    # Menggambar
    # =====================================================================
    def _render(self):
        """Membaca semua data dari database lalu menggambar ulang seluruh dashboard."""
        for widget in self.winfo_children():
            widget.destroy()
        data = dashboard_service.get_dashboard(self.user_id)

        self._build_header(data)

        utama = ctk.CTkFrame(self, fg_color="transparent")
        utama.pack(fill="x", padx=19, pady=(4, 0))
        utama.grid_columnconfigure(0, weight=3, uniform="kolom")
        utama.grid_columnconfigure(1, weight=2, uniform="kolom")
        kiri = ctk.CTkFrame(utama, fg_color="transparent")
        kiri.grid(row=0, column=0, sticky="nsew")
        kanan = ctk.CTkFrame(utama, fg_color="transparent")
        kanan.grid(row=0, column=1, sticky="nsew")

        self._build_habits_card(kiri, data["habits"])        # kartu paling menonjol
        self._build_week_card(kiri, data["week"])
        self._build_streak_card(kanan, data["streak"])
        self._build_level_card(kanan, data["level"])
        self._build_challenge_card(kanan, data["challenges"])

        bawah = ctk.CTkFrame(self, fg_color="transparent")
        bawah.pack(fill="x", padx=19, pady=(0, 16))
        for kolom in range(3):
            bawah.grid_columnconfigure(kolom, weight=1, uniform="kartu")
        self._build_achievements_card(bawah, data["achievements"])
        self._build_journal_card(bawah, data["journal"])
        self._build_finance_card(bawah, data["finance"])

    def _build_header(self, data):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(20, 6))
        teks = ctk.CTkFrame(header, fg_color="transparent")
        teks.pack(side="left")
        ctk.CTkLabel(teks, text=f"{data['greeting']}, {data['name']}! 👋", text_color=TEXT,
                     font=ctk.CTkFont(size=26, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(teks, text=data["date_text"], text_color=TEXT_SECONDARY,
                     font=ctk.CTkFont(size=14)).pack(anchor="w")
        ThemeSwitch(header).pack(side="right", anchor="n")

    # ---------- Pembantu ----------
    def _card(self, parent, judul, stretch=False):
        """Kartu kosong bertajuk. Mengembalikan frame tempat isi kartu diletakkan.

        stretch=True dipakai untuk kartu TERAKHIR di sebuah kolom: kartu itu melebar ke bawah
        mengisi sisa tinggi kolom (kolom kiri dan kanan jadi sama tinggi, tanpa lubang kosong),
        dan isinya ditaruh di tengah ruang sisa tersebut."""
        kartu = ctk.CTkFrame(parent, corner_radius=12, fg_color=SURFACE)
        if stretch:
            kartu.pack(fill="both", expand=True, padx=5, pady=5)
        else:
            kartu.pack(fill="x", padx=5, pady=5)
        ctk.CTkLabel(kartu, text=judul, text_color=TEXT,
                     font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", padx=18, pady=(14, 4))
        if not stretch:
            return kartu
        isi = ctk.CTkFrame(kartu, fg_color="transparent")
        isi.pack(fill="x", expand=True)          # ruang sisa dibagi rata di atas dan bawah isi
        return isi

    def _grid_card(self, parent, kolom, judul):
        """Kartu kosong bertajuk untuk baris bawah (grid 3 kolom)."""
        kartu = ctk.CTkFrame(parent, corner_radius=12, fg_color=SURFACE)
        kartu.grid(row=0, column=kolom, sticky="nsew", padx=5, pady=5)
        ctk.CTkLabel(kartu, text=judul, text_color=TEXT,
                     font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", padx=16, pady=(14, 4))
        return kartu

    def _text(self, parent, teks, ukuran=13, warna=TEXT_SECONDARY, tebal=False, padx=18, pady=(0, 2),
              wrap=0):
        """wrap = lebar bungkus teks (px), atau "auto" agar mengikuti lebar kartu."""
        label = ctk.CTkLabel(parent, text=teks, text_color=warna, justify="left",
                             wraplength=0 if wrap == "auto" else wrap,
                             font=ctk.CTkFont(size=ukuran, weight="bold" if tebal else "normal"))
        label.pack(anchor="w", padx=padx, pady=pady)
        if wrap == "auto":
            self._auto_wrap(parent, label, padx)
        return label

    def _auto_wrap(self, kartu, label, padx):
        """Lebar bungkus teks mengikuti lebar kartu, supaya teks tidak menyisakan ruang
        kosong di sisi kanan. Lebar event dalam piksel layar, wraplength dalam satuan
        CustomTkinter, jadi dibagi dulu dengan skala layar (mis. 1,5 untuk skala 150%)."""
        def sesuaikan(event):
            skala = getattr(kartu, "_get_widget_scaling", lambda: 1.0)()
            label.configure(wraplength=max(100, int(event.width / skala) - 2 * padx))
        kartu.bind("<Configure>", sesuaikan)

    def _link(self, parent, teks, halaman, padx=14, bawah=False):
        """Tombol tautan ke halaman lain. bawah=True menempelkannya di dasar kartu, jadi
        tautan di baris kartu yang sama sejajar walau isi kartunya beda tinggi."""
        tombol = ctk.CTkButton(parent, text=teks, height=28, fg_color="transparent",
                               text_color=PRIMARY, hover_color=("#E2E8F0", "#334155"),
                               anchor="w", font=ctk.CTkFont(size=13),
                               command=lambda: self._go(halaman))
        if bawah:
            tombol.pack(side="bottom", anchor="w", padx=padx, pady=(2, 10))
        else:
            tombol.pack(anchor="w", padx=padx, pady=(2, 10))
        return tombol

    def _go(self, halaman):
        """Pindah ke halaman lain lewat pengait yang dipasang MainLayout."""
        pindah = getattr(self.app, "navigate", None)
        if pindah is not None:
            self.after(10, lambda: pindah(halaman))   # tunda: tombol tidak boleh dihapus saat dijalankan

    # =====================================================================
    # Kartu kiri
    # =====================================================================
    def _build_habits_card(self, parent, h):
        kartu = self._card(parent, "✅ Kebiasaan Hari Ini")
        if h["total"]:
            persen = round(h["rate"] * 100)
            self._text(kartu, f"{h['done']} dari {h['total']} target selesai  ·  {persen}%", 14)
        else:
            self._text(kartu, "Tidak ada target wajib hari ini", 14)
        bar = ctk.CTkProgressBar(kartu, height=10, progress_color=SUCCESS)
        bar.pack(fill="x", padx=18, pady=(2, 6))
        bar.set(h["rate"] or 0)

        # Label pesan kesalahan: baru dipasang saat dibutuhkan (_toggle), supaya tidak
        # ada baris kosong di antara progress bar dan daftar kebiasaan
        self.message_label = ctk.CTkLabel(kartu, text="", text_color="#DC2626",
                                          font=ctk.CTkFont(size=12))

        if not h["rows"]:
            if h["habit_count"] == 0:
                self._text(kartu, "Kamu belum punya kebiasaan. Mulai dari satu yang kecil dulu.", 13, pady=(8, 4))
            else:
                self._text(kartu, "Tidak ada kebiasaan yang perlu dikerjakan hari ini. Nikmati harimu! 🌿",
                           13, pady=(8, 4))
        for baris in h["rows"]:
            self._habit_row(kartu, baris)
        self.habits_link = self._link(kartu, "Buka My Habits →", "habits")

    def _habit_row(self, parent, row):
        habit = row["habit"]
        warna = category_color(habit["category"])
        baris = ctk.CTkFrame(parent, fg_color="transparent")
        baris.pack(fill="x", padx=18, pady=3)

        var = ctk.BooleanVar(value=row["done"])
        ctk.CTkCheckBox(
            baris, text=habit["name"], variable=var, checkbox_width=20, checkbox_height=20,
            fg_color=warna, hover_color=warna, border_color=warna,
            text_color=TEXT_SECONDARY if row["done"] else TEXT,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=lambda hid=habit["id"], v=var: self._toggle(hid, v),
        ).pack(side="left")
        category_chip(baris, habit["category"]).pack(side="left", padx=8)
        if row["weekly"]:
            selesai, target = row["weekly_progress"]
            info = f"Mingguan {selesai}/{target}"
        else:
            info = f"🔥 {row['streak_current']} {row['streak_unit']}"
        ctk.CTkLabel(baris, text=info, text_color=TEXT_SECONDARY,
                     font=ctk.CTkFont(size=12)).pack(side="right")

    def _toggle(self, habit_id, var):
        """Centang dari dashboard: sama persis dengan di My Habits (lewat progress_service)."""
        pesan = []
        try:
            if var.get():
                pesan = progress_service.complete_with_rewards(self.user_id, habit_id)
            else:
                progress_service.undo_completion(self.user_id, habit_id)
        except ValueError as error:
            self.message_label.configure(text=str(error))
            self.message_label.pack(anchor="w", padx=18, before=self.habits_link)
            return
        # Tunda sebentar: kotak centang tidak boleh dihapus saat masih menjalankan perintahnya
        self.after(10, lambda: self._after_toggle(pesan))

    def _after_toggle(self, pesan):
        self._render()
        if pesan:
            InfoDialog(self, title="Pencapaian baru!", message="\n".join(pesan))

    def _build_week_card(self, parent, week):
        kartu = self._card(parent, "📈 Perkembangan Minggu Ini", stretch=True)
        batang = ctk.CTkFrame(kartu, fg_color="transparent")
        batang.pack(fill="x", padx=18, pady=(2, 4))
        for kolom in range(7):
            batang.grid_columnconfigure(kolom, weight=1, uniform="hari")
        for kolom, hari in enumerate(week["days"]):
            sel = ctk.CTkFrame(batang, fg_color="transparent")
            sel.grid(row=0, column=kolom, sticky="n")
            ada_angka = hari["rate"] is not None and not hari["is_future"]
            ctk.CTkLabel(sel, text=f"{round(hari['rate'] * 100)}%" if ada_angka else "—",
                         text_color=TEXT_SECONDARY, font=ctk.CTkFont(size=10)).pack()
            bar = ctk.CTkProgressBar(sel, orientation="vertical", width=16, height=80,
                                     progress_color=bar_color(hari["rate"]) if ada_angka else SUCCESS)
            bar.pack(pady=3)
            bar.set(hari["rate"] if ada_angka else 0)
            ctk.CTkLabel(sel, text=hari["label"], text_color=TEXT if hari["is_today"] else TEXT_SECONDARY,
                         font=ctk.CTkFont(size=12, weight="bold" if hari["is_today"] else "normal")).pack()
        if week["total"]:
            ringkas = (f"Rata-rata minggu ini: {round(week['rate'] * 100)}%  "
                       f"({week['done']} dari {week['total']} target)")
        else:
            ringkas = "Belum ada target minggu ini."
        self._text(kartu, ringkas, 12, pady=(4, 14))

    # =====================================================================
    # Kartu kanan
    # =====================================================================
    def _build_streak_card(self, parent, streak):
        kartu = self._card(parent, "🔥 Streak Keseluruhan")
        self._text(kartu, f"{streak['current']} hari", 28, TEXT, True, pady=(0, 0))
        self._text(kartu, f"Terpanjang {streak['longest']} hari", 12, pady=(0, 14))

    def _build_level_card(self, parent, level):
        kartu = self._card(parent, f"⭐ Level {level['level']}")
        self._text(kartu, f"{level['total']} poin", 22, TEXT, True, pady=(0, 2))
        bar = ctk.CTkProgressBar(kartu, height=8)
        bar.pack(fill="x", padx=18, pady=(2, 4))
        bar.set(level["into_level"] / level["per_level"])
        self._text(kartu, f"{level['to_next']} poin lagi ke Level {level['level'] + 1}", 12, pady=(0, 14))

    def _build_challenge_card(self, parent, tantangan):
        kartu = self._card(parent, "🏆 Tantangan Aktif", stretch=True)
        if not tantangan["shown"]:
            self._text(kartu, "Belum ada tantangan aktif.", 13, pady=(0, 2))
            self._link(kartu, "Mulai tantangan →", "challenges")
            return
        for item in tantangan["shown"]:
            self._text(kartu, item["name"], 14, TEXT, True, pady=(4, 0))
            self._text(kartu, f"Hari {item['done_days']} dari {item['days']}", 12, pady=(0, 2))
            bar = ctk.CTkProgressBar(kartu, height=6, progress_color=WARNING)
            bar.pack(fill="x", padx=18, pady=(0, 2))
            bar.set(item["done_days"] / item["days"])
            if item["today_total"]:
                status = f"Hari ini: {item['today_done']} dari {item['today_total']} kebiasaan"
                if item["today_done"] == item["today_total"]:
                    status += " ✓"
            else:
                status = "Hari ini: tidak ada kebiasaan wajib"
            self._text(kartu, status, 12, pady=(0, 6))
        if tantangan["extra"]:
            self._text(kartu, f"+{tantangan['extra']} tantangan lainnya", 12, pady=(0, 2))
        self._link(kartu, "Buka Challenges →", "challenges")

    # =====================================================================
    # Baris bawah
    # =====================================================================
    def _build_achievements_card(self, parent, lencana):
        kartu = self._grid_card(parent, 0, "🏅 Lencana Terbaru")
        if not lencana:
            self._text(kartu, "Belum ada lencana. Selesaikan kebiasaanmu untuk mendapatkannya.", 12,
                       padx=16, wrap="auto")
        for item in lencana:
            self._text(kartu, item["name"], 13, TEXT, True, padx=16, pady=(2, 0))
            self._text(kartu, f"{short_date(item['earned_date'])}  ·  +{item['bonus_points']} poin",
                       11, padx=16, pady=(0, 4))
        self._link(kartu, "Lihat semua →", "achievements", padx=12, bawah=True)

    def _build_journal_card(self, parent, jurnal):
        kartu = self._grid_card(parent, 1, "📓 Jurnal")
        self._text(kartu, f"{jurnal['this_month']} entri bulan ini", 14, TEXT, True, padx=16, pady=(0, 2))
        if jurnal["latest"]:
            self._text(kartu, f"Terakhir: {jurnal['latest']['title']}", 12, padx=16, wrap="auto")
            self._text(kartu, short_date(jurnal["latest"]["entry_date"]), 11, padx=16, pady=(0, 4))
        else:
            self._text(kartu, "Belum ada jurnal.", 12, padx=16, pady=(0, 4))
        self._link(kartu, "Tulis jurnal →", "journal", padx=12, bawah=True)

    def _build_finance_card(self, parent, keuangan):
        kartu = self._grid_card(parent, 2, "💰 Keuangan")
        self._text(kartu, format_rupiah(keuangan["balance"]), 18,
                   EXPENSE_COLOR if keuangan["balance"] < 0 else TEXT, True, padx=16, pady=(0, 0))
        self._text(kartu, "Saldo", 11, padx=16, pady=(0, 4))
        self._text(kartu, f"Masuk bulan ini: {format_rupiah(keuangan['income'])}", 12, INCOME_COLOR, padx=16)
        self._text(kartu, f"Keluar bulan ini: {format_rupiah(keuangan['expense'])}", 12, EXPENSE_COLOR,
                   padx=16, pady=(0, 4))
        self._link(kartu, "Buka Financial Tracker →", "finance", padx=12, bawah=True)