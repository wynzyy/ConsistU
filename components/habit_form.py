import customtkinter as ctk

from components.dialogs import show_centered
from services import habit_service
from services.theme_service import SURFACE, TEXT, TEXT_SECONDARY, category_color

# Jenis jadwal di database -> teks yang dilihat pengguna
SCHEDULE_LABELS = {
    "daily": "Setiap hari",
    "specific_days": "Hari tertentu",
    "weekly_target": "Target mingguan",
    "custom": "Setiap N hari",
}
LABEL_TO_TYPE = {label: kode for kode, label in SCHEDULE_LABELS.items()}


class HabitFormDialog(ctk.CTkToplevel):
    WIDTH = 400
    MAX_HEIGHT = 540

    def __init__(self, parent, user_id, on_saved, habit=None):
        super().__init__(parent)
        self.user_id = user_id
        self.on_saved = on_saved
        self.habit = habit

        self.title("Ubah Kebiasaan" if habit else "Tambah Kebiasaan")
        self.resizable(False, False)
        self.configure(fg_color=SURFACE)

        # Ukuran menyesuaikan layar (termasuk skala Windows) agar tombol Simpan terlihat
        show_centered(self, parent, self.WIDTH, self.MAX_HEIGHT)
        root = parent.winfo_toplevel()

        # ----- Variabel penampung isian -----
        tipe = habit["schedule_type"] if habit else "daily"
        self.name_var = ctk.StringVar(value=habit["name"] if habit else "")
        self.desc_var = ctk.StringVar(value=(habit["description"] or "") if habit else "")
        self.category_var = ctk.StringVar(value=habit["category"] if habit else "Other")
        self.schedule_var = ctk.StringVar(value=SCHEDULE_LABELS[tipe])
        self.day_vars = [
            ctk.BooleanVar(value=bool(habit) and i in habit["days"]) for i in range(7)
        ]
        self.weekly_var = ctk.StringVar(
            value=str((habit["weekly_target"] if habit else None) or 3))
        self.interval_var = ctk.StringVar(
            value=str((habit["interval_days"] if habit else None) or 2))

        # ----- Bagian bawah (tombol) dipasang PERTAMA agar selalu terlihat -----
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(side="bottom", fill="x", padx=24, pady=(4, 14))
        ctk.CTkButton(footer, text="Simpan", width=110,
                      command=self._save).pack(side="right")
        ctk.CTkButton(footer, text="Batal", width=90, fg_color="transparent",
                      border_width=1, text_color=TEXT,
                      command=self.destroy).pack(side="right", padx=(0, 8))
        self.error_label = ctk.CTkLabel(
            self, text="", text_color="#DC2626", wraplength=350,
            font=ctk.CTkFont(size=12))
        self.error_label.pack(side="bottom", padx=24, anchor="w")

        # ----- Judul + isian formulir (area ini bisa di-scroll) -----
        ctk.CTkLabel(
            self, text="Ubah Kebiasaan" if habit else "Kebiasaan Baru", text_color=TEXT,
            font=ctk.CTkFont(size=19, weight="bold"),
        ).pack(padx=24, pady=(16, 0), anchor="w")

        self.body = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.body.pack(fill="both", expand=True, padx=16, pady=(0, 4))

        self._label("Nama kebiasaan *")
        ctk.CTkEntry(self.body, textvariable=self.name_var, height=32).pack(fill="x", padx=12)
        self._label("Deskripsi (opsional)")
        ctk.CTkEntry(self.body, textvariable=self.desc_var, height=32).pack(fill="x", padx=12)

        self._label("Kategori")
        self.category_menu = ctk.CTkOptionMenu(
            self.body, values=habit_service.CATEGORIES, variable=self.category_var,
            width=200, command=self._on_category_change)
        self.category_menu.pack(anchor="w", padx=12)
        self._on_category_change(self.category_var.get())   # warna awal

        self._label("Jadwal")
        ctk.CTkOptionMenu(self.body, values=list(SCHEDULE_LABELS.values()),
                          variable=self.schedule_var, width=200,
                          command=self._on_schedule_change).pack(anchor="w", padx=12)

        # Area yang isinya berubah mengikuti jenis jadwal
        self.schedule_area = ctk.CTkFrame(self.body, fg_color="transparent")
        self.schedule_area.pack(fill="x", padx=12, pady=(10, 0))
        self._build_schedule_area()

        if habit:
            ctk.CTkLabel(
                self.body, wraplength=340, justify="left", text_color=TEXT_SECONDARY,
                font=ctk.CTkFont(size=12),
                text="Catatan: mengubah jadwal akan menghitung streak dari hari ini. "
                     "Riwayat penyelesaian tetap tersimpan.",
            ).pack(padx=12, pady=(14, 8), anchor="w")

        self.bind("<Escape>", lambda event: self.destroy())
        self.transient(root)
        self.after(100, self._make_modal)

    # ---------- Pembantu tampilan ----------
    def _label(self, text):
        ctk.CTkLabel(self.body, text=text, text_color=TEXT_SECONDARY,
                     font=ctk.CTkFont(size=13)).pack(padx=12, pady=(8, 3), anchor="w")

    def _make_modal(self):
        self.grab_set()
        self.focus()

    def _on_category_change(self, value):
        warna = category_color(value)
        self.category_menu.configure(fg_color=warna, button_color=warna,
                                     button_hover_color=warna)

    def _on_schedule_change(self, _value):
        self._build_schedule_area()

    def _build_schedule_area(self):
        for widget in self.schedule_area.winfo_children():
            widget.destroy()
        tipe = LABEL_TO_TYPE[self.schedule_var.get()]

        if tipe == "specific_days":
            ctk.CTkLabel(self.schedule_area, text="Pilih hari:", text_color=TEXT_SECONDARY,
                         font=ctk.CTkFont(size=13)).pack(anchor="w")
            grid = ctk.CTkFrame(self.schedule_area, fg_color="transparent")
            grid.pack(anchor="w", pady=(4, 0))
            for i, nama in enumerate(habit_service.DAY_NAMES):
                ctk.CTkCheckBox(grid, text=nama, variable=self.day_vars[i],
                                width=76).grid(row=i // 4, column=i % 4,
                                               pady=4, sticky="w")
        elif tipe == "weekly_target":
            ctk.CTkLabel(self.schedule_area, text="Berapa kali per minggu?",
                         text_color=TEXT_SECONDARY, font=ctk.CTkFont(size=13)).pack(anchor="w")
            ctk.CTkOptionMenu(self.schedule_area, values=[str(n) for n in range(1, 8)],
                              variable=self.weekly_var, width=100).pack(anchor="w", pady=(4, 0))
        elif tipe == "custom":
            ctk.CTkLabel(self.schedule_area, text="Ulangi setiap berapa hari?",
                         text_color=TEXT_SECONDARY, font=ctk.CTkFont(size=13)).pack(anchor="w")
            ctk.CTkOptionMenu(self.schedule_area, values=[str(n) for n in range(2, 31)],
                              variable=self.interval_var, width=100).pack(anchor="w", pady=(4, 0))

    # ---------- Simpan ----------
    def _save(self):
        tipe = LABEL_TO_TYPE[self.schedule_var.get()]
        data = dict(
            name=self.name_var.get(),
            category=self.category_var.get(),
            description=self.desc_var.get(),
            schedule_type=tipe,
            days=[i for i, var in enumerate(self.day_vars) if var.get()],
            weekly_target=int(self.weekly_var.get()),
            interval_days=int(self.interval_var.get()),
        )
        try:
            if self.habit is None:
                habit_service.add_habit(self.user_id, **data)
            else:
                habit_service.update_habit(self.user_id, self.habit["id"], **data)
        except ValueError as error:
            self.error_label.configure(text=str(error))   # tampilkan, dialog tetap terbuka
            return
        self.destroy()
        self.on_saved()