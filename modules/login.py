import customtkinter as ctk

from services import auth_service, session_service
from services.auth_service import AuthError

BG = ("#F8FAFC", "#0F172A")
SURFACE = ("#FFFFFF", "#1E293B")
TEXT = ("#1E293B", "#F8FAFC")
TEXT_SECONDARY = ("#64748B", "#94A3B8")
PRIMARY = ("#2563EB", "#3B82F6")

class LoginFrame(ctk.CTkFrame):
    def __init__(self, parent, app, message=None):
        super().__init__(parent, fg_color=BG)
        self.app = app

        card = ctk.CTkFrame(self, corner_radius=16, fg_color=SURFACE)
        card.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            card, text="ConsistU",
            font=ctk.CTkFont(size=32, weight="bold"), text_color=PRIMARY,
        ).pack(padx=50, pady=(30, 0))
        ctk.CTkLabel(
            card, text="Build Habits. Track Progress. Stay Consistent.",
            font=ctk.CTkFont(size=12), text_color=TEXT_SECONDARY,
        ).pack(padx=50, pady=(0, 20))

        self.username_entry = ctk.CTkEntry(
            card, width=280, height=38, placeholder_text="Username"
        )
        self.username_entry.pack(padx=50, pady=6)

        self.password_entry = ctk.CTkEntry(
            card, width=280, height=38, placeholder_text="Kata sandi", show="•"
        )
        self.password_entry.pack(padx=50, pady=6)

        self.show_password = ctk.CTkCheckBox(
            card, text="Tampilkan kata sandi", command=self._toggle_password,
            text_color=TEXT_SECONDARY, font=ctk.CTkFont(size=12),
        )
        self.show_password.pack(padx=50, pady=(4, 8), anchor="w")
        
        self.message_label = ctk.CTkLabel(
            card, text="", wraplength=280, font=ctk.CTkFont(size=12)
        )

        self.message_label.pack(padx=50, pady=(0, 4))
        if message:
            self.message_label.configure(text=message, text_color="#16A34A")

        ctk.CTkButton(
            card, text="Login", width=280, height=40, command=self._handle_login
        ).pack(padx=50, pady=(4, 8))

        ctk.CTkButton(
            card, text="Belum punya akun? Daftar", width=280, height=32,
            fg_color="transparent", text_color=PRIMARY,
            hover_color=("#E2E8F0", "#334155"), command=self.app.show_register,
        ).pack(padx=50, pady=(0, 30))

        self.username_entry.bind("<Return>", lambda event: self._handle_login())
        self.password_entry.bind("<Return>", lambda event: self._handle_login())
        self.username_entry.focus()


    def _toggle_password(self):
        self.password_entry.configure(
            show="" if self.show_password.get() else "•"
        )

    def _show_error(self, text):
        self.message_label.configure(text=text, text_color="#DC2626")

    def _handle_login(self):
        username = self.username_entry.get()
        password = self.password_entry.get()

        if not username.strip() or not password:
            self._show_error("Username dan kata sandi wajib diisi.")
            return

        try:
            user = auth_service.login_user(username, password)
        except AuthError as error:
            self._show_error(str(error))
            return

        session_service.start_session(user)   
        self.app.show_after_login()
