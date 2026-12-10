import customtkinter as ctk

from services.theme_service import SURFACE, TEXT, TEXT_SECONDARY

DANGER = "#DC2626"          # merah untuk tindakan berbahaya
DANGER_HOVER = "#B91C1C"


def ui_scale(window):
    """Skala tampilan Windows: 100% = 1.0, 125% = 1.25, 150% = 1.5, dst."""
    return max(window.winfo_fpixels("1i") / 96, 1.0)


def show_centered(dialog, parent, width, max_height):
    skala = ui_scale(dialog)
    tinggi_layar = dialog.winfo_screenheight()               # piksel asli
    tinggi = min(max_height, int(tinggi_layar / skala) - 160)

    root = parent.winfo_toplevel()
    lebar_asli = int(width * skala)
    tinggi_asli = int(tinggi * skala)
    x = root.winfo_x() + (root.winfo_width() - lebar_asli) // 2
    y = root.winfo_y() + (root.winfo_height() - tinggi_asli) // 2
    y = max(10, min(y, tinggi_layar - tinggi_asli - 80))     # sisakan ruang untuk taskbar
    dialog.geometry(f"{width}x{tinggi}+{max(x, 0)}+{y}")
    return tinggi


class ConfirmDialog(ctk.CTkToplevel):
    WIDTH = 380
    HEIGHT = 190

    def __init__(self, parent, title, message, confirm_text,
                 on_confirm, danger=False):
        super().__init__(parent)
        self.on_confirm = on_confirm

        self.title(title)
        self.resizable(False, False)
        self.configure(fg_color=SURFACE)
        show_centered(self, parent, self.WIDTH, self.HEIGHT)

        ctk.CTkLabel(
            self, text=title, text_color=TEXT,
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(padx=26, pady=(22, 6), anchor="w")
        ctk.CTkLabel(
            self, text=message, text_color=TEXT_SECONDARY, wraplength=320,
            justify="left", font=ctk.CTkFont(size=13),
        ).pack(padx=26, anchor="w")

        # Tombol di dasar jendela
        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.pack(side="bottom", fill="x", padx=26, pady=(0, 20))

        confirm_button = ctk.CTkButton(
            buttons, text=confirm_text, width=120, command=self._confirm)
        if danger:
            confirm_button.configure(fg_color=DANGER, hover_color=DANGER_HOVER)
        confirm_button.pack(side="right")

        ctk.CTkButton(
            buttons, text="Batal", width=90, fg_color="transparent",
            border_width=1, text_color=TEXT, command=self.destroy,
        ).pack(side="right", padx=(0, 8))

        self.bind("<Escape>", lambda event: self.destroy())   # Esc = batal
        self.transient(parent.winfo_toplevel())
        self.after(100, self._make_modal)

    def _make_modal(self):
        self.grab_set()
        self.focus()

    def _confirm(self):
        self.destroy()        # tutup dulu...
        self.on_confirm()     # ...baru jalankan aksinya



class InfoDialog(ctk.CTkToplevel):
    WIDTH = 380

    def __init__(self, parent, title, message, button_text="Oke"):
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.configure(fg_color=SURFACE)
        tinggi = 160 + 26 * (message.count("\n") + 1)
        show_centered(self, parent, self.WIDTH, tinggi)

        ctk.CTkLabel(
            self, text=title, text_color=TEXT,
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(padx=26, pady=(22, 6), anchor="w")
        ctk.CTkLabel(
            self, text=message, text_color=TEXT_SECONDARY, wraplength=320,
            justify="left", font=ctk.CTkFont(size=13),
        ).pack(padx=26, anchor="w")
        ctk.CTkButton(
            self, text=button_text, width=100, command=self.destroy,
        ).pack(side="bottom", anchor="e", padx=26, pady=(0, 20))

        self.bind("<Escape>", lambda event: self.destroy())
        self.transient(parent.winfo_toplevel())
        self.after(100, self._make_modal)

    def _make_modal(self):
        self.grab_set()
        self.focus()