import customtkinter as ctk

from services import session_service, theme_service
from services.theme_service import TEXT_SECONDARY


class ThemeSwitch(ctk.CTkSwitch):
    def __init__(self, parent):
        user_id = session_service.get_user_id()
        sedang_gelap = theme_service.get_user_theme(user_id) == "dark"

        super().__init__(
            parent, text="Mode Gelap", command=self._on_toggle,
            text_color=TEXT_SECONDARY,
        )
        self.user_id = user_id
        if sedang_gelap:
            self.select()

    def _on_toggle(self):
        theme = "dark" if self.get() == 1 else "light"
        theme_service.apply_theme(theme)                  
        theme_service.set_user_theme(self.user_id, theme) 