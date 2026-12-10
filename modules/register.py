import customtkinter as ctk

from services import auth_service
from services.auth_service import AuthError

BG = ("#F8FAFC", "#0F172A")
SURFACE = ("#FFFFFF", "#1E293B")
TEXT_SECONDARY = ("#64748B", "#94A3B8")
PRIMARY = ("#2563EB", "#3B82F6")


class RegisterFrame(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color=BG)
        self.app = app

        card = ctk.CTkFrame(self, corner_radius=16, fg_color=SURFACE)
        card.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            card, text="Buat Akun",
            font=ctk.CTkFont(size=28, weight="bold"), text_color=PRIMARY,
        ).pack(padx=50, pady=(30, 0))
        ctk.CTkLabel(
            card, text="Mulai perjalanan konsistensimu.",
            font=ctk.CTkFont(size=12), text_color=TEXT_SECONDARY,
        ).pack(padx=50, pady=(0, 16))

        self.username_entry = ctk.CTkEntry(
            card, width=280, height=38, placeholder_text="Username"
        )
        self.username_entry.pack(padx=50, pady=6)
        ctk.CTkLabel(
            card, text="3-20 karakter: huruf, angka, atau _",
            font=ctk.CTkFont(size=11), text_color=TEXT_SECONDARY,
        ).pack(padx=50, anchor="w")

        self.password_entry = ctk.CTkEntry(
            card, width=280, height=38, placeholder_text="Kata sandi", show="•"
        )
        self.password_entry.pack(padx=50, pady=(10, 6))
        ctk.CTkLabel(
            card, text="Minimal 8 karakter",
            font=ctk.CTkFont(size=11), text_color=TEXT_SECONDARY,
        ).pack(padx=50, anchor="w")

        self.confirm_entry = ctk.CTkEntry(
            card, width=280, height=38,
            placeholder_text="Ulangi kata sandi", show="•",
        )
        self.confirm_entry.pack(padx=50, pady=(10, 6))

        self.show_password = ctk.CTkCheckBox(
            card, text="Tampilkan kata sandi", command=self._toggle_password,
            text_color=TEXT_SECONDARY, font=ctk.CTkFont(size=12),
        )
        self.show_password.pack(padx=50, pady=(4, 8), anchor="w")

        self.error_label = ctk.CTkLabel(
            card, text="", text_color="#DC2626",
            wraplength=280, font=ctk.CTkFont(size=12),
        )
        self.error_label.pack(padx=50, pady=(0, 4))

        ctk.CTkButton(
            card, text="Daftar", width=280, height=40,
            command=self._handle_register,
        ).pack(padx=50, pady=(4, 8))

        ctk.CTkButton(
            card, text="Sudah punya akun? Login", width=280, height=32,
            fg_color="transparent", text_color=PRIMARY,
            hover_color=("#E2E8F0", "#334155"), command=self.app.show_login,
        ).pack(padx=50, pady=(0, 30))

        self.confirm_entry.bind("<Return>", lambda event: self._handle_register())
        self.username_entry.focus()

    def _toggle_password(self):
        tampil = "" if self.show_password.get() else "•"
        self.password_entry.configure(show=tampil)
        self.confirm_entry.configure(show=tampil)

    def _handle_register(self):
        username = self.username_entry.get()
        password = self.password_entry.get()
        confirm = self.confirm_entry.get()

        if password != confirm:
            self.error_label.configure(text="Kata sandi dan pengulangannya tidak sama.")
            return

        try:
            auth_service.register_user(username, password)
        except AuthError as error:
            self.error_label.configure(text=str(error))
            return

        self.app.show_login(message="Akun berhasil dibuat. Silakan login.")