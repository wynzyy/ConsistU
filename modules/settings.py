import customtkinter as ctk

from components.dialogs import ConfirmDialog, DANGER, DANGER_HOVER
from components.navbar import ThemeSwitch
from services import auth_service, profile_service, session_service
from services.auth_service import AuthError
from services.theme_service import BG, SURFACE, TEXT, TEXT_SECONDARY

NOT_SET = "Belum dipilih"


class SettingsFrame(ctk.CTkScrollableFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color=BG)
        self.app = app
        self.user_id = session_service.get_user_id()

        # Data awal dari database, untuk mengisi formulir
        profile = profile_service.get_profile(self.user_id)
        settings = profile_service.get_settings(self.user_id)
        self.name_var = ctk.StringVar(value=profile["display_name"])
        self.status_var = ctk.StringVar(value=profile["status"] or "")
        self.goal_var = ctk.StringVar(value=settings["goal"] or NOT_SET)
        self.target_var = ctk.StringVar(value=str(settings["daily_habit_target"]))
        self.time_var = ctk.StringVar(value=settings["time_preference"] or NOT_SET)

        ctk.CTkLabel(
            self, text="Pengaturan",
            font=ctk.CTkFont(size=28, weight="bold"), text_color=TEXT,
        ).pack(anchor="w", padx=30, pady=(24, 8))

        self._build_profile_card()
        self._build_preferences_card()
        self._build_save_row()
        self._build_theme_card()
        self._build_password_card()
        self._build_delete_card()

    # ---------- Pembantu tampilan ----------
    def _card(self, title):
        card = ctk.CTkFrame(self, corner_radius=12, fg_color=SURFACE)
        card.pack(fill="x", padx=30, pady=8)
        ctk.CTkLabel(
            card, text=title, text_color=TEXT,
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(anchor="w", padx=24, pady=(18, 4))
        return card

    def _field_label(self, card, text):
        ctk.CTkLabel(
            card, text=text, text_color=TEXT_SECONDARY,
            font=ctk.CTkFont(size=13),
        ).pack(anchor="w", padx=24, pady=(8, 4))

    def _show_message(self, label, text, ok):
        label.configure(text=text, text_color="#16A34A" if ok else "#DC2626")

    # ---------- Bagian-bagian halaman ----------
    def _build_profile_card(self):
        card = self._card("Profil")
        self._field_label(card, "Nama tampilan *")
        ctk.CTkEntry(card, textvariable=self.name_var, height=38).pack(
            fill="x", padx=24)
        self._field_label(card, "Status atau jurusan (opsional)")
        ctk.CTkEntry(card, textvariable=self.status_var, height=38).pack(
            fill="x", padx=24, pady=(0, 20))

    def _build_preferences_card(self):
        card = self._card("Preferensi")
        self._field_label(card, "Fokus utama")
        ctk.CTkOptionMenu(
            card, values=[NOT_SET] + profile_service.GOALS,
            variable=self.goal_var, width=240,
        ).pack(anchor="w", padx=24)
        self._field_label(card, "Target kebiasaan per hari")
        ctk.CTkOptionMenu(
            card, values=[str(n) for n in range(1, 11)],
            variable=self.target_var, width=120,
        ).pack(anchor="w", padx=24)
        self._field_label(card, "Waktu favorit")
        ctk.CTkOptionMenu(
            card, values=[NOT_SET] + profile_service.TIME_PREFERENCES,
            variable=self.time_var, width=240,
        ).pack(anchor="w", padx=24, pady=(0, 20))

    def _build_save_row(self):
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", padx=30, pady=4)
        ctk.CTkButton(row, text="Simpan Perubahan", width=180,
                      command=self._save).pack(side="left")
        self.save_message = ctk.CTkLabel(row, text="", font=ctk.CTkFont(size=13))
        self.save_message.pack(side="left", padx=16)

    def _build_theme_card(self):
        card = self._card("Tampilan")
        ctk.CTkLabel(
            card, text="Perubahan tema langsung berlaku dan tersimpan otomatis.",
            text_color=TEXT_SECONDARY, font=ctk.CTkFont(size=13),
        ).pack(anchor="w", padx=24, pady=(0, 8))
        ThemeSwitch(card).pack(anchor="w", padx=24, pady=(0, 20))

    def _build_password_card(self):
        card = self._card("Keamanan")
        self._field_label(card, "Kata sandi lama")
        self.old_pw_entry = ctk.CTkEntry(card, height=38, show="•")
        self.old_pw_entry.pack(fill="x", padx=24)
        self._field_label(card, "Kata sandi baru (minimal 8 karakter)")
        self.new_pw_entry = ctk.CTkEntry(card, height=38, show="•")
        self.new_pw_entry.pack(fill="x", padx=24)
        self._field_label(card, "Ulangi kata sandi baru")
        self.confirm_pw_entry = ctk.CTkEntry(card, height=38, show="•")
        self.confirm_pw_entry.pack(fill="x", padx=24, pady=(0, 12))

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=24, pady=(0, 20))
        ctk.CTkButton(row, text="Ubah Kata Sandi", width=180,
                      command=self._change_password).pack(side="left")
        self.password_message = ctk.CTkLabel(
            row, text="", wraplength=380, font=ctk.CTkFont(size=13))
        self.password_message.pack(side="left", padx=16)

    def _build_delete_card(self):
        card = self._card("Hapus Akun")
        ctk.CTkLabel(
            card, wraplength=520, justify="left", text_color=TEXT_SECONDARY,
            text="Menghapus akun akan menghapus seluruh datamu secara permanen "
                 "dan tidak bisa dikembalikan.",
            font=ctk.CTkFont(size=13),
        ).pack(anchor="w", padx=24, pady=(0, 4))
        self._field_label(card, "Masukkan kata sandi untuk melanjutkan")
        self.delete_pw_entry = ctk.CTkEntry(card, height=38, show="•")
        self.delete_pw_entry.pack(fill="x", padx=24, pady=(0, 12))

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=24, pady=(0, 20))
        ctk.CTkButton(
            row, text="Hapus Akun Saya", width=180,
            fg_color=DANGER, hover_color=DANGER_HOVER,
            command=self._ask_delete_account,
        ).pack(side="left")
        self.delete_message = ctk.CTkLabel(
            row, text="", wraplength=380, font=ctk.CTkFont(size=13))
        self.delete_message.pack(side="left", padx=16)


    # ---------- Aksi tombol ----------
    def _save(self):
        goal = self.goal_var.get()
        time_pref = self.time_var.get()
        try:
            profile_service.save_settings(
                user_id=self.user_id,
                display_name=self.name_var.get(),
                status=self.status_var.get(),
                goal=None if goal == NOT_SET else goal,
                daily_target=int(self.target_var.get()),
                time_preference=None if time_pref == NOT_SET else time_pref,
            )
        except ValueError as error:
            self._show_message(self.save_message, str(error), ok=False)
            return
        self._show_message(self.save_message, "Perubahan tersimpan.", ok=True)

    def _change_password(self):
        old = self.old_pw_entry.get()
        new = self.new_pw_entry.get()
        confirm = self.confirm_pw_entry.get()

        if not old or not new:
            self._show_message(self.password_message,
                               "Kata sandi lama dan baru wajib diisi.", ok=False)
            return
        if new != confirm:
            self._show_message(self.password_message,
                               "Kata sandi baru dan pengulangannya tidak sama.", ok=False)
            return

        try:
            auth_service.change_password(self.user_id, old, new)
        except AuthError as error:
            self._show_message(self.password_message, str(error), ok=False)
            return

        for entry in (self.old_pw_entry, self.new_pw_entry, self.confirm_pw_entry):
            entry.delete(0, "end")               # kosongkan kolom setelah berhasil
        self._show_message(self.password_message,
                           "Kata sandi berhasil diubah.", ok=True)
    
    def _ask_delete_account(self):
        if not self.delete_pw_entry.get():
            self._show_message(
                self.delete_message,
                "Masukkan kata sandi untuk menghapus akun.",
                 ok=False
            )
            return
        ConfirmDialog(
            self, title="Hapus Akun",
            message="Akun dan seluruh datamu akan dihapus permanen. "
                    "Tindakan ini tidak bisa dibatalkan. Lanjutkan?",
            confirm_text="Ya, Hapus", on_confirm=self._delete_account,
            danger=True,
        )

    def _delete_account(self):
        try:
            auth_service.delete_account(self.user_id, self.delete_pw_entry.get())
        except AuthError as error:
            self._show_message(self.delete_message, str(error), ok=False)
            return
        self.app.logout(message="Akun berhasil dihapus.")