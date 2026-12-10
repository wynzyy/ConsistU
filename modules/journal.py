from datetime import date

import customtkinter as ctk

from components.dialogs import ConfirmDialog, DANGER
from services import journal_service, session_service
from services.theme_service import BG, SURFACE, TEXT, TEXT_SECONDARY

MONTH_NAMES = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
               "Agustus", "September", "Oktober", "November", "Desember"]
SECTION_COLORS = {
    "highlights": "#D97706",
    "thoughts": "#2563EB",
    "reflection": "#7C3AED",
    "gratitude": "#059669",
    "lessons": "#DB2777",
}
LABEL_TO_KEY = {label: key for key, label in journal_service.SECTION_LABELS.items()}
ALL_SECTIONS = "Semua bagian"
HOVER = ("#E2E8F0", "#334155")


def format_date(iso):
    """'2026-12-09' -> '9 Desember 2026'."""
    tahun, bulan, hari = iso.split("-")
    return f"{int(hari)} {MONTH_NAMES[int(bulan) - 1]} {tahun}"


def section_chip(parent, key, kecil=False):
    """Label kecil berwarna untuk satu bagian refleksi."""
    return ctk.CTkLabel(
        parent, text=f" {journal_service.SECTION_LABELS[key]} ",
        fg_color=SECTION_COLORS[key], text_color="white", corner_radius=6,
        height=18 if kecil else 20, font=ctk.CTkFont(size=10 if kecil else 11, weight="bold"),
    )


class JournalFrame(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color=BG)
        self.app = app
        self.user_id = session_service.get_user_id()
        self.selected_id = None          # id entri yang sedang dibuka
        self.editing_id = None           # id entri yang sedang diubah (None = entri baru)
        self.section_boxes = {}          # kunci bagian -> (frame, textbox) di editor
        self.section_buttons = {}        # kunci bagian -> tombol "+ ..." di editor
        self._search_job = None
        self.filter_var = ctk.StringVar(value=ALL_SECTIONS)

        # ----- Bagian atas -----
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(24, 8))
        ctk.CTkLabel(header, text="Daily Journal", text_color=TEXT,
                     font=ctk.CTkFont(size=28, weight="bold")).pack(side="left")
        ctk.CTkButton(header, text="+ Tulis Jurnal", width=140,
                      command=self._start_new).pack(side="right")

        # ----- Dua panel -----
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=30, pady=(0, 24))
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        kiri = ctk.CTkFrame(body, width=320, corner_radius=12, fg_color=SURFACE)
        kiri.grid(row=0, column=0, sticky="ns", padx=(0, 14))
        kiri.pack_propagate(False)                       # lebar tetap 320

        self.search_entry = ctk.CTkEntry(kiri, height=34, placeholder_text="Cari jurnal...")
        self.search_entry.pack(fill="x", padx=14, pady=(14, 6))
        self.search_entry.bind("<KeyRelease>", lambda event: self._schedule_search())
        ctk.CTkOptionMenu(
            kiri, values=[ALL_SECTIONS] + list(LABEL_TO_KEY), variable=self.filter_var,
            command=lambda _nilai: self._refresh_list(), width=200,
        ).pack(anchor="w", padx=14, pady=(0, 6))
        self.info_label = ctk.CTkLabel(kiri, text="", text_color=TEXT_SECONDARY,
                                       font=ctk.CTkFont(size=12))
        self.info_label.pack(anchor="w", padx=16)
        self.list_frame = ctk.CTkScrollableFrame(kiri, fg_color="transparent")
        self.list_frame.pack(fill="both", expand=True, padx=6, pady=(4, 8))

        self.detail = ctk.CTkScrollableFrame(body, corner_radius=12, fg_color=SURFACE)
        self.detail.grid(row=0, column=1, sticky="nsew")

        self._refresh_list()
        self._show_empty()

    # =====================================================================
    # Daftar di kiri
    # =====================================================================
    def _schedule_search(self):
        if self._search_job is not None:
            self.after_cancel(self._search_job)
        self._search_job = self.after(250, self._refresh_list)

    def _refresh_list(self):
        self._search_job = None
        for widget in self.list_frame.winfo_children():
            widget.destroy()

        pilihan = self.filter_var.get()
        bagian = None if pilihan == ALL_SECTIONS else LABEL_TO_KEY[pilihan]
        kata = self.search_entry.get()
        hasil = journal_service.search_entries(self.user_id, kata, bagian)
        entries, total = hasil["entries"], hasil["total"]

        if total > len(entries):
            self.info_label.configure(
                text=f"Menampilkan {len(entries)} dari {total} jurnal. Persempit pencarianmu.")
        else:
            self.info_label.configure(text=f"{total} jurnal")

        if not entries:
            ada_penyaring = bool(kata.strip()) or bagian is not None
            teks = ("Tidak ada jurnal yang cocok." if ada_penyaring else
                    "Belum ada jurnal.\nKlik \"+ Tulis Jurnal\" untuk memulai.")
            ctk.CTkLabel(self.list_frame, text=teks, text_color=TEXT_SECONDARY,
                         font=ctk.CTkFont(size=13)).pack(pady=30)
            return
        for entry in entries:
            self._build_card(entry)

    def _build_card(self, entry):
        dipilih = entry["id"] == self.selected_id
        kartu = ctk.CTkFrame(self.list_frame, corner_radius=10, fg_color=BG,
                             border_width=2 if dipilih else 0, border_color=SECTION_COLORS["thoughts"])
        kartu.pack(fill="x", padx=6, pady=4)
        ctk.CTkLabel(kartu, text=format_date(entry["entry_date"]), text_color=TEXT_SECONDARY,
                     font=ctk.CTkFont(size=11)).pack(anchor="w", padx=12, pady=(8, 0))
        ctk.CTkLabel(kartu, text=entry["title"], text_color=TEXT, wraplength=250,
                     justify="left", font=ctk.CTkFont(size=13, weight="bold")
                     ).pack(anchor="w", padx=12)
        if entry["preview"]:
            ctk.CTkLabel(kartu, text=entry["preview"], text_color=TEXT_SECONDARY,
                         wraplength=250, justify="left", font=ctk.CTkFont(size=11)
                         ).pack(anchor="w", padx=12, pady=(2, 0))
        chips = ctk.CTkFrame(kartu, fg_color="transparent")
        chips.pack(anchor="w", padx=12, pady=(4, 8))
        for key in entry["filled"]:
            section_chip(chips, key, kecil=True).pack(side="left", padx=(0, 4))
        self._bind_click(kartu, lambda i=entry["id"]: self._select(i))

    def _bind_click(self, widget, command):
        widget.bind("<Button-1>", lambda event: command())
        for anak in widget.winfo_children():
            self._bind_click(anak, command)

    def _select(self, entry_id):
        self.selected_id = entry_id
        self.after(10, self._after_select)     # tunda: kartu tidak boleh dihapus saat diklik

    def _after_select(self):
        self._refresh_list()
        self._show_read()

    # =====================================================================
    # Panel kanan
    # =====================================================================
    def _clear_detail(self):
        for widget in self.detail.winfo_children():
            widget.destroy()

    def _show_empty(self):
        self._clear_detail()
        ctk.CTkLabel(
            self.detail, text_color=TEXT_SECONDARY, font=ctk.CTkFont(size=14),
            text="Pilih jurnal di sebelah kiri untuk membacanya,\natau klik \"+ Tulis Jurnal\".",
        ).pack(pady=80)

    # ---------- Membaca ----------
    def _show_read(self):
        self._clear_detail()
        entry = journal_service.get_entry(self.user_id, self.selected_id)
        if entry is None:
            self.selected_id = None
            self._show_empty()
            return

        # Judul memenuhi lebar panel; tombol di bawahnya (aman di jendela berukuran minimum)
        ctk.CTkLabel(self.detail, text=entry["title"], text_color=TEXT, wraplength=340,
                     justify="left", font=ctk.CTkFont(size=22, weight="bold")
                     ).pack(anchor="w", padx=20, pady=(18, 0))

        meta = format_date(entry["entry_date"])
        ctk.CTkLabel(self.detail, text=meta, text_color=TEXT_SECONDARY,
                     font=ctk.CTkFont(size=13)).pack(anchor="w", padx=20, pady=(2, 0))
        riwayat = f"Dibuat {entry['created_at'][:16]}"
        if entry["updated_at"] != entry["created_at"]:
            riwayat += f"  ·  Diubah {entry['updated_at'][:16]}"
        ctk.CTkLabel(self.detail, text=riwayat, text_color=TEXT_SECONDARY,
                     font=ctk.CTkFont(size=11)).pack(anchor="w", padx=20, pady=(0, 8))

        tombol = ctk.CTkFrame(self.detail, fg_color="transparent")
        tombol.pack(anchor="w", padx=20, pady=(0, 6))
        ctk.CTkButton(tombol, text="Ubah", width=60, height=28, fg_color="transparent",
                      border_width=1, text_color=TEXT, hover_color=HOVER,
                      command=lambda: self._start_edit(entry["id"])).pack(side="left", padx=(0, 6))
        ctk.CTkButton(tombol, text="Hapus", width=60, height=28, fg_color="transparent",
                      border_width=1, border_color=DANGER, text_color=DANGER, hover_color=HOVER,
                      command=lambda: self._ask_delete(entry)).pack(side="left")

        if entry["content"]:
            ctk.CTkLabel(self.detail, text=entry["content"], text_color=TEXT, wraplength=340,
                         justify="left", anchor="w", font=ctk.CTkFont(size=14)
                         ).pack(anchor="w", padx=20, pady=(4, 8))
        for key in journal_service.SECTIONS:
            if entry[key]:
                section_chip(self.detail, key).pack(anchor="w", padx=20, pady=(10, 2))
                ctk.CTkLabel(self.detail, text=entry[key], text_color=TEXT, wraplength=340,
                             justify="left", anchor="w", font=ctk.CTkFont(size=13)
                             ).pack(anchor="w", padx=20)
        ctk.CTkLabel(self.detail, text="").pack(pady=8)      # sedikit ruang di bawah

    # ---------- Menulis / mengubah ----------
    def _start_new(self):
        self._show_edit(None)

    def _start_edit(self, entry_id):
        entry = journal_service.get_entry(self.user_id, entry_id)
        if entry is not None:
            self._show_edit(entry)

    def _field_label(self, text):
        ctk.CTkLabel(self.detail, text=text, text_color=TEXT_SECONDARY,
                     font=ctk.CTkFont(size=13)).pack(anchor="w", padx=20, pady=(10, 3))

    def _show_edit(self, entry):
        self._clear_detail()
        self.editing_id = entry["id"] if entry else None
        self.section_boxes = {}
        self.section_buttons = {}

        ctk.CTkLabel(self.detail, text="Ubah Jurnal" if entry else "Jurnal Baru",
                     text_color=TEXT, font=ctk.CTkFont(size=22, weight="bold")
                     ).pack(anchor="w", padx=20, pady=(18, 0))

        self._field_label("Judul *")
        self.title_entry = ctk.CTkEntry(self.detail, height=34)
        self.title_entry.pack(fill="x", padx=20)
        if entry:
            self.title_entry.insert(0, entry["title"])

        self._field_label("Tanggal (YYYY-MM-DD)")
        baris_tanggal = ctk.CTkFrame(self.detail, fg_color="transparent")
        baris_tanggal.pack(anchor="w", padx=20)
        self.date_entry = ctk.CTkEntry(baris_tanggal, width=140, height=34)
        self.date_entry.pack(side="left")
        self.date_entry.insert(0, entry["entry_date"] if entry else self._today())
        ctk.CTkButton(baris_tanggal, text="Hari ini", width=80, height=30, fg_color="transparent",
                      border_width=1, text_color=TEXT, hover_color=HOVER,
                      command=self._set_today).pack(side="left", padx=8)

        self._field_label("Isi bebas")
        self.content_box = ctk.CTkTextbox(self.detail, height=150, wrap="word")
        self.content_box.pack(fill="x", padx=20)
        if entry and entry["content"]:
            self.content_box.insert("1.0", entry["content"])

        self._field_label("Bagian refleksi (opsional, tambahkan yang kamu mau)")
        baris_tombol = ctk.CTkFrame(self.detail, fg_color="transparent")
        baris_tombol.pack(anchor="w", padx=20)
        for i, key in enumerate(journal_service.SECTIONS):
            tombol = ctk.CTkButton(
                baris_tombol, text=f"+ {journal_service.SECTION_LABELS[key]}", width=130, height=28,
                fg_color="transparent", border_width=1, text_color=TEXT, hover_color=HOVER,
                command=lambda k=key: self._add_section(k))
            tombol.grid(row=i // 3, column=i % 3, padx=(0, 6), pady=3)
            self.section_buttons[key] = tombol

        self.sections_area = ctk.CTkFrame(self.detail, fg_color="transparent")
        self.sections_area.pack(fill="x", padx=20)
        if entry:
            for key in entry["filled"]:
                self._add_section(key, entry[key])      # bagian yang sudah terisi langsung tampil

        self.error_label = ctk.CTkLabel(self.detail, text="", text_color="#DC2626",
                                        wraplength=340, justify="left", font=ctk.CTkFont(size=12))
        self.error_label.pack(anchor="w", padx=20, pady=(12, 0))
        baris_aksi = ctk.CTkFrame(self.detail, fg_color="transparent")
        baris_aksi.pack(anchor="w", padx=20, pady=(6, 20))
        ctk.CTkButton(baris_aksi, text="Simpan", width=110, command=self._save).pack(side="left")
        ctk.CTkButton(baris_aksi, text="Batal", width=90, fg_color="transparent", border_width=1,
                      text_color=TEXT, hover_color=HOVER, command=self._cancel
                      ).pack(side="left", padx=8)

    @staticmethod
    def _today():
        return date.today().isoformat()

    def _set_today(self):
        self.date_entry.delete(0, "end")
        self.date_entry.insert(0, self._today())

    def _add_section(self, key, teks=""):
        if key in self.section_boxes:
            return
        frame = ctk.CTkFrame(self.sections_area, fg_color="transparent")
        frame.pack(fill="x", pady=(10, 0))
        kepala = ctk.CTkFrame(frame, fg_color="transparent")
        kepala.pack(fill="x")
        section_chip(kepala, key).pack(side="left")
        ctk.CTkButton(kepala, text="Hapus bagian", width=90, height=22, fg_color="transparent",
                      text_color=TEXT_SECONDARY, hover_color=HOVER, font=ctk.CTkFont(size=11),
                      command=lambda k=key: self._remove_section(k)).pack(side="right")
        kotak = ctk.CTkTextbox(frame, height=90, wrap="word")
        kotak.pack(fill="x", pady=(4, 0))
        if teks:
            kotak.insert("1.0", teks)
        self.section_boxes[key] = (frame, kotak)
        self.section_buttons[key].configure(state="disabled")

    def _remove_section(self, key):
        if key in self.section_boxes:
            frame, _kotak = self.section_boxes.pop(key)
            frame.destroy()
            self.section_buttons[key].configure(state="normal")

    def _save(self):
        sections = {key: kotak.get("1.0", "end") for key, (_f, kotak) in self.section_boxes.items()}
        try:
            if self.editing_id is None:
                entry_id = journal_service.add_entry(
                    self.user_id, self.title_entry.get(), self.content_box.get("1.0", "end"),
                    sections, self.date_entry.get())
            else:
                journal_service.update_entry(
                    self.user_id, self.editing_id, self.title_entry.get(),
                    self.content_box.get("1.0", "end"), sections, self.date_entry.get())
                entry_id = self.editing_id
        except ValueError as error:
            self.error_label.configure(text=str(error))     # tampilkan, isianmu tidak hilang
            return
        self.selected_id = entry_id
        self.after(10, self._after_save)

    def _after_save(self):
        # Kosongkan pencarian agar entri yang baru disimpan pasti terlihat di daftar
        self.search_entry.delete(0, "end")
        self.filter_var.set(ALL_SECTIONS)
        self._refresh_list()
        self._show_read()

    def _cancel(self):
        if self.editing_id is not None:
            self.selected_id = self.editing_id
            self._show_read()
        else:
            self._show_empty()

    # ---------- Hapus ----------
    def _ask_delete(self, entry):
        ConfirmDialog(
            self, title="Hapus Jurnal",
            message=f"Jurnal \"{entry['title']}\" akan dihapus permanen. Lanjutkan?",
            confirm_text="Ya, Hapus", danger=True,
            on_confirm=lambda entry_id=entry["id"]: self._delete(entry_id),
        )

    def _delete(self, entry_id):
        try:
            journal_service.delete_entry(self.user_id, entry_id)
        except ValueError:
            pass                                   # sudah tidak ada: cukup muat ulang tampilan
        self.selected_id = None
        self._refresh_list()
        self._show_empty()