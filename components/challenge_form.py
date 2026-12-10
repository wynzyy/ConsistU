import customtkinter as ctk

from components.dialogs import show_centered
from services import challenge_service, habit_service
from services.theme_service import SURFACE, TEXT, TEXT_SECONDARY

class ChallengeStartDialog(ctk.CTkToplevel):
    WIDTH = 420
    MAX_HEIGHT = 520

    def __init__(self, parent, user_id, program, on_started, preselect=()):
        super().__init__(parent)
        self.user_id = user_id
        self.program = program
        self.on_started = on_started
        self.habit_vars = {}          # id kebiasaan -> BooleanVar kotak centang

        self.title(program["name"])
        self.resizable(False, False)
        self.configure(fg_color=SURFACE)
        show_centered(self, parent, self.WIDTH, self.MAX_HEIGHT)

        # Bagian bawah dipasang PERTAMA agar tombol selalu terlihat
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(side="bottom", fill="x", padx=24, pady=(4, 14))
        ctk.CTkButton(footer, text="Mulai Tantangan", width=140,
                      command=self._start).pack(side="right")
        ctk.CTkButton(footer, text="Batal", width=90, fg_color="transparent",
                      border_width=1, text_color=TEXT,
                      command=self.destroy).pack(side="right", padx=(0, 8))
        self.error_label = ctk.CTkLabel(
            self, text="", text_color="#DC2626", wraplength=370,
            font=ctk.CTkFont(size=12))
        self.error_label.pack(side="bottom", padx=24, anchor="w")

        ctk.CTkLabel(
            self, text=program["name"], text_color=TEXT,
            font=ctk.CTkFont(size=19, weight="bold"),
        ).pack(padx=24, pady=(16, 2), anchor="w")
        ctk.CTkLabel(
            self, text_color=TEXT_SECONDARY, wraplength=370, justify="left",
            font=ctk.CTkFont(size=12),
            text="Pilih kebiasaan yang ingin dimasukkan. Hari ini langsung dihitung "
                 "sebagai hari pertama. Jika ada hari wajib yang terlewat, tantangan "
                 "dinyatakan gagal.",
        ).pack(padx=24, anchor="w")

        body = ctk.CTkScrollableFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=16, pady=(8, 4))

        habits = habit_service.get_habits(user_id)
        if not habits:
            ctk.CTkLabel(
                body, text_color=TEXT_SECONDARY, font=ctk.CTkFont(size=13),
                text="Belum ada kebiasaan.\nTambahkan dulu di menu My Habits.",
            ).pack(pady=30)
        for habit in habits:
            weekly = habit["schedule_type"] == "weekly_target"
            var = ctk.BooleanVar(value=(habit["id"] in preselect) and not weekly)
            teks = f"{habit['name']}  ·  {habit_service.describe_schedule(habit)}"
            kotak = ctk.CTkCheckBox(body, text=teks, variable=var, text_color=TEXT,
                                    text_color_disabled=TEXT_SECONDARY)
            kotak.pack(anchor="w", padx=12, pady=5)
            if weekly:                    # hari bebas -> tidak bisa dihitung per hari
                kotak.configure(state="disabled", text=teks + "  (target mingguan: tidak bisa)")
            self.habit_vars[habit["id"]] = var

        self.transient(parent.winfo_toplevel())
        self.bind("<Escape>", lambda event: self.destroy())
        self.after(100, self._make_modal)

    def _make_modal(self):
        self.grab_set()
        self.focus()

    def _start(self):
        ids = [hid for hid, var in self.habit_vars.items() if var.get()]
        try:
            challenge_service.start_challenge(self.user_id, self.program["days"], ids)
        except ValueError as error:
            self.error_label.configure(text=str(error))
            return
        self.destroy()          # tutup dulu, baru muat ulang halaman
        self.on_started()