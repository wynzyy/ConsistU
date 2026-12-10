import customtkinter as ctk

from services import habit_service, profile_service, session_service, theme_service
from services.theme_service import BG, SURFACE, TEXT, TEXT_SECONDARY

RECOMMENDED_HABITS = [
    ("Minum air 8 gelas", "Health"),
    ("Olahraga 15 menit", "Health"),
    ("Belajar 30 menit", "Education"),
    ("Membaca 10 halaman", "Education"),
    ("Merencanakan hari", "Productivity"),
    ("Menulis jurnal singkat", "Personal Development"),
    ("Tidur sebelum jam 11 malam", "Lifestyle"),
]
TOTAL_STEPS = 3
NO_PREFERENCE = "Tidak ada preferensi"


class OnboardingFrame(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color=BG)
        self.app = app
        self.step = 1
        user_id = session_service.get_user_id()

        self.name_var = ctk.StringVar(value=profile_service.get_display_name(user_id))
        self.status_var = ctk.StringVar()
        self.theme_var = ctk.StringVar(
            value=theme_service.get_user_theme(user_id).capitalize()
        )
        self.goal_var = ctk.StringVar(value="")          
        self.target_var = ctk.StringVar(value="3")       
        self.time_var = ctk.StringVar(value=NO_PREFERENCE)
        self.habit_vars = {
            nama: ctk.BooleanVar(value=False) for nama, _ in RECOMMENDED_HABITS
        }

        # ----- Kartu -----
        card = ctk.CTkFrame(self, width=560, height=560,
                            corner_radius=16, fg_color=SURFACE)
        card.place(relx=0.5, rely=0.5, anchor="center")
        card.pack_propagate(False)   # ukuran kartu tetap

        self.step_label = ctk.CTkLabel(
            card, text="", font=ctk.CTkFont(size=12), text_color=TEXT_SECONDARY
        )
        self.step_label.pack(padx=40, pady=(24, 4), anchor="w")
        self.progress = ctk.CTkProgressBar(card, height=8)
        self.progress.pack(padx=40, fill="x")
        self.title_label = ctk.CTkLabel(
            card, text="", font=ctk.CTkFont(size=24, weight="bold"), text_color=TEXT
        )
        self.title_label.pack(padx=40, pady=(16, 0), anchor="w")

        # Bagian bawah dipasang SEBELUM isi, agar isi mengisi sisa ruang
        footer = ctk.CTkFrame(card, fg_color="transparent")
        footer.pack(side="bottom", fill="x", padx=40, pady=(0, 24))
        self.error_label = ctk.CTkLabel(
            card, text="", text_color="#DC2626", wraplength=480,
            font=ctk.CTkFont(size=12),
        )
        self.error_label.pack(side="bottom", padx=40, anchor="w")

        self.content = ctk.CTkFrame(card, fg_color="transparent")
        self.content.pack(fill="both", expand=True, padx=40, pady=12)

        # ----- Tombol navigasi -----
        self.back_btn = ctk.CTkButton(
            footer, text="Kembali", width=100, fg_color="transparent",
            border_width=1, text_color=TEXT, command=self._back,
        )
        self.back_btn.pack(side="left")
        self.next_btn = ctk.CTkButton(footer, text="Lanjut", width=120,
                                      command=self._next)
        self.next_btn.pack(side="right")
        self.skip_btn = ctk.CTkButton(
            footer, text="Lewati", width=100, fg_color="transparent",
            text_color=TEXT_SECONDARY, hover_color=("#E2E8F0", "#334155"),
            command=self._skip,
        )

        self._show_step(1)

    # ---------- Pembantu tampilan ----------
    def _label(self, text):
        ctk.CTkLabel(
            self.content, text=text, text_color=TEXT_SECONDARY,
            font=ctk.CTkFont(size=13),
        ).pack(anchor="w", pady=(8, 4))

    def _show_step(self, step):
        self.step = step
        self.error_label.configure(text="")
        for widget in self.content.winfo_children():
            widget.destroy()                    

        self.step_label.configure(text=f"Langkah {step} dari {TOTAL_STEPS}")
        self.progress.set(step / TOTAL_STEPS)
        self.back_btn.configure(state="normal" if step > 1 else "disabled")
        self.next_btn.configure(text="Selesai" if step == TOTAL_STEPS else "Lanjut")

        if step == 1:
            self.title_label.configure(text="Kenalan dulu yuk")
            self.skip_btn.pack_forget()          
            self._build_step1()
        elif step == 2:
            self.title_label.configure(text="Apa tujuanmu?")
            self.skip_btn.pack(side="right", padx=(0, 8))
            self._build_step2()
        else:
            self.title_label.configure(text="Kebiasaan pertamamu")
            self.skip_btn.pack(side="right", padx=(0, 8))
            self._build_step3()

    def _build_step1(self):
        self._label("Nama tampilan *")
        ctk.CTkEntry(self.content, textvariable=self.name_var,
                     height=38).pack(fill="x")
        self._label("Status atau jurusan (opsional, contoh: Mahasiswa Sains Data)")
        ctk.CTkEntry(self.content, textvariable=self.status_var,
                     height=38).pack(fill="x")
        self._label("Tema tampilan")
        ctk.CTkSegmentedButton(
            self.content, values=["Light", "Dark"], variable=self.theme_var,
            command=self._on_theme_change,
        ).pack(anchor="w")

    def _build_step2(self):
        self._label("Fokus utamamu")
        for goal in profile_service.GOALS:
            ctk.CTkRadioButton(
                self.content, text=goal, variable=self.goal_var, value=goal
            ).pack(anchor="w", pady=3)
        self._label("Target kebiasaan per hari")
        ctk.CTkOptionMenu(
            self.content, values=[str(n) for n in range(1, 11)],
            variable=self.target_var, width=120,
        ).pack(anchor="w")
        self._label("Waktu favorit untuk berkegiatan")
        ctk.CTkOptionMenu(
            self.content, values=[NO_PREFERENCE] + profile_service.TIME_PREFERENCES,
            variable=self.time_var, width=200,
        ).pack(anchor="w")

    def _build_step3(self):
        self._label("Centang yang ingin kamu mulai. Hanya yang dicentang yang disimpan.")
        for nama, kategori in RECOMMENDED_HABITS:
            ctk.CTkCheckBox(
                self.content, text=f"{nama}  ·  {kategori}",
                variable=self.habit_vars[nama],
            ).pack(anchor="w", pady=4)

    # ---------- Aksi tombol ----------
    def _on_theme_change(self, value):
        theme_service.apply_theme(value.lower())   

    def _back(self):
        if self.step > 1:
            self._show_step(self.step - 1)

    def _next(self):
        if self.step == 1 and not self.name_var.get().strip():
            self.error_label.configure(text="Nama tampilan wajib diisi.")
            return
        if self.step < TOTAL_STEPS:
            self._show_step(self.step + 1)
        else:
            self._finish()

    def _skip(self):
        if self.step == 2:        
            self.goal_var.set("")
            self.target_var.set("3")
            self.time_var.set(NO_PREFERENCE)
            self._show_step(3)
        elif self.step == 3:      
            for var in self.habit_vars.values():
                var.set(False)
            self._finish()

    def _finish(self):
        time_pref = self.time_var.get()
        try:
            profile_service.save_onboarding(
                user_id=session_service.get_user_id(),
                display_name=self.name_var.get(),
                status=self.status_var.get(),
                theme=self.theme_var.get().lower(),
                goal=self.goal_var.get() or None,
                daily_target=int(self.target_var.get()),
                time_preference=None if time_pref == NO_PREFERENCE else time_pref,
            )
        except ValueError as error:
            self.error_label.configure(text=str(error))
            return

       # Simpan hanya kebiasaan yang dicentang (satu transaksi)
        dipilih = [(nama, kategori) for nama, kategori in RECOMMENDED_HABITS
                   if self.habit_vars[nama].get()]
        habit_service.add_recommended_habits(session_service.get_user_id(), dipilih)
        self.app.show_dashboard()