from datetime import date

import customtkinter as ctk

from components.dialogs import show_centered
from services import finance_service
from services.theme_service import (EXPENSE_COLOR, INCOME_COLOR, SURFACE, TEXT,
                                    TEXT_SECONDARY, finance_color)

TYPE_BY_LABEL = {"Pemasukan": "income", "Pengeluaran": "expense"}
LABEL_BY_TYPE = {tipe: label for label, tipe in TYPE_BY_LABEL.items()}
HOVER = ("#E2E8F0", "#334155")


class TransactionDialog(ctk.CTkToplevel):
    WIDTH = 400
    MAX_HEIGHT = 520

    def __init__(self, parent, user_id, on_saved, transaction=None):
        super().__init__(parent)
        self.user_id = user_id
        self.on_saved = on_saved
        self.transaction = transaction

        self.title("Ubah Transaksi" if transaction else "Catat Transaksi")
        self.resizable(False, False)
        self.configure(fg_color=SURFACE)
        show_centered(self, parent, self.WIDTH, self.MAX_HEIGHT)   # muat di layar & di atas taskbar
        root = parent.winfo_toplevel()

        tipe_awal = transaction["tx_type"] if transaction else "expense"
        self.type_var = ctk.StringVar(value=LABEL_BY_TYPE[tipe_awal])
        self.category_var = ctk.StringVar(
            value=transaction["category"] if transaction else finance_service.CATEGORIES[tipe_awal][0])

        # ----- Bagian bawah (tombol) dipasang PERTAMA agar selalu terlihat -----
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(side="bottom", fill="x", padx=24, pady=(4, 14))
        ctk.CTkButton(footer, text="Simpan", width=110, command=self._save).pack(side="right")
        ctk.CTkButton(footer, text="Batal", width=90, fg_color="transparent", border_width=1,
                      text_color=TEXT, command=self.destroy).pack(side="right", padx=(0, 8))
        self.error_label = ctk.CTkLabel(self, text="", text_color="#DC2626", wraplength=350,
                                        font=ctk.CTkFont(size=12))
        self.error_label.pack(side="bottom", padx=24, anchor="w")

        # ----- Judul + isian (bisa di-scroll) -----
        ctk.CTkLabel(self, text="Ubah Transaksi" if transaction else "Transaksi Baru",
                     text_color=TEXT, font=ctk.CTkFont(size=19, weight="bold")
                     ).pack(padx=24, pady=(16, 0), anchor="w")
        self.body = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.body.pack(fill="both", expand=True, padx=16, pady=(0, 4))

        self._label("Jenis")
        self.type_button = ctk.CTkSegmentedButton(
            self.body, values=list(TYPE_BY_LABEL), variable=self.type_var,
            command=self._on_type_change)
        self.type_button.pack(anchor="w", padx=12)

        self._label("Nominal (rupiah) *")
        self.amount_entry = ctk.CTkEntry(self.body, height=32,
                                         placeholder_text="Contoh: 25000 atau 25.000")
        self.amount_entry.pack(fill="x", padx=12)
        if transaction:
            self.amount_entry.insert(0, str(transaction["amount"]))

        self._label("Kategori")
        self.category_menu = ctk.CTkOptionMenu(
            self.body, values=list(finance_service.CATEGORIES[tipe_awal]),
            variable=self.category_var, width=200, command=self._on_category_change)
        self.category_menu.pack(anchor="w", padx=12)

        self._label("Tanggal (YYYY-MM-DD)")
        baris_tanggal = ctk.CTkFrame(self.body, fg_color="transparent")
        baris_tanggal.pack(anchor="w", padx=12)
        self.date_entry = ctk.CTkEntry(baris_tanggal, width=140, height=32)
        self.date_entry.pack(side="left")
        self.date_entry.insert(0, transaction["tx_date"] if transaction else date.today().isoformat())
        ctk.CTkButton(baris_tanggal, text="Hari ini", width=80, height=28, fg_color="transparent",
                      border_width=1, text_color=TEXT, hover_color=HOVER,
                      command=self._set_today).pack(side="left", padx=8)

        self._label("Keterangan (opsional, maks 100 karakter)")
        self.desc_entry = ctk.CTkEntry(self.body, height=32)
        self.desc_entry.pack(fill="x", padx=12, pady=(0, 8))
        if transaction and transaction["description"]:
            self.desc_entry.insert(0, transaction["description"])

        self._apply_colors()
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

    def _set_today(self):
        self.date_entry.delete(0, "end")
        self.date_entry.insert(0, date.today().isoformat())

    def _current_type(self):
        return TYPE_BY_LABEL[self.type_var.get()]

    def _apply_colors(self):
        warna_jenis = INCOME_COLOR if self._current_type() == "income" else EXPENSE_COLOR
        self.type_button.configure(selected_color=warna_jenis, selected_hover_color=warna_jenis)
        warna_kategori = finance_color(self.category_var.get())
        self.category_menu.configure(fg_color=warna_kategori, button_color=warna_kategori,
                                     button_hover_color=warna_kategori)

    def _on_type_change(self, _nilai):
        daftar = list(finance_service.CATEGORIES[self._current_type()])
        self.category_menu.configure(values=daftar)
        if self.category_var.get() not in daftar:
            self.category_var.set(daftar[0])
        self._apply_colors()

    def _on_category_change(self, _nilai):
        self._apply_colors()

    # ---------- Simpan ----------
    def _save(self):
        data = dict(
            tx_type=self._current_type(),
            category=self.category_var.get(),
            amount=self.amount_entry.get(),
            description=self.desc_entry.get(),
            tx_date=self.date_entry.get(),
        )
        try:
            if self.transaction is None:
                finance_service.add_transaction(self.user_id, **data)
            else:
                finance_service.update_transaction(self.user_id, self.transaction["id"], **data)
        except ValueError as error:
            self.error_label.configure(text=str(error))     # tampilkan, isianmu tidak hilang
            return
        self.destroy()
        self.on_saved()