from datetime import date

import customtkinter as ctk

from components.cards import category_chip
from components.dialogs import ConfirmDialog, DANGER, InfoDialog
from components.habit_form import HabitFormDialog
from services import habit_service, points_service, progress_service, session_service
from services.theme_service import BG, SURFACE, TEXT, TEXT_SECONDARY, category_color

HOVER = ("#E2E8F0", "#334155")


class HabitsFrame(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color=BG)
        self.app = app
        self.user_id = session_service.get_user_id()

        # ----- Bagian atas: judul + tombol tambah -----
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(24, 4))
        ctk.CTkLabel(header, text="My Habits", text_color=TEXT,
                     font=ctk.CTkFont(size=28, weight="bold")).pack(side="left")
        ctk.CTkButton(header, text="+ Tambah Kebiasaan", width=170,
                      command=self._open_form).pack(side="right")

        # ----- Ringkasan hari ini (kiri) dan poin + level (kanan) -----
        baris_info = ctk.CTkFrame(self, fg_color="transparent")
        baris_info.pack(fill="x", padx=30)
        self.summary_label = ctk.CTkLabel(baris_info, text="", text_color=TEXT_SECONDARY,
                                          font=ctk.CTkFont(size=14))
        self.summary_label.pack(side="left")
        self.points_label = ctk.CTkLabel(baris_info, text="", text_color=TEXT,
                                         font=ctk.CTkFont(size=14, weight="bold"))
        self.points_label.pack(side="right")
        self.progress = ctk.CTkProgressBar(self, height=8)
        self.progress.pack(fill="x", padx=30, pady=(6, 4))
        self.message_label = ctk.CTkLabel(self, text="", text_color="#DC2626",
                                          font=ctk.CTkFont(size=12))
        self.message_label.pack(anchor="w", padx=30)

        # ----- Daftar kebiasaan (bisa di-scroll) -----
        self.list_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.list_frame.pack(fill="both", expand=True, padx=20, pady=(4, 20))

        self._refresh()

    # ---------- Memuat ulang tampilan dari database ----------
    def _refresh(self):
        for widget in self.list_frame.winfo_children():
            widget.destroy()
        self.message_label.configure(text="")
        info_poin = points_service.get_level_info(self.user_id)
        self.points_label.configure(
            text=f"⭐ {info_poin['total']} poin  ·  Level {info_poin['level']}  "
                 f"({info_poin['to_next']} poin lagi ke level {info_poin['level'] + 1})")

        ringkasan = habit_service.get_today_summary(self.user_id)
        total, selesai = ringkasan["total"], ringkasan["done_count"]
        if total:
            self.summary_label.configure(
                text=f"Hari ini: {selesai} dari {total} kebiasaan selesai")
            self.progress.set(selesai / total)
        else:
            self.summary_label.configure(text="Tidak ada kebiasaan harian yang dijadwalkan hari ini")
            self.progress.set(0)

        habits = habit_service.get_habits(self.user_id)
        if not habits:
            ctk.CTkLabel(
                self.list_frame, text_color=TEXT_SECONDARY, font=ctk.CTkFont(size=14),
                text="Belum ada kebiasaan.\nKlik \"+ Tambah Kebiasaan\" untuk memulai.",
            ).pack(pady=60)
            return
        for habit in habits:
            self._build_row(habit)

    def _build_row(self, habit):
        hari_ini = date.today()
        terjadwal = habit_service.is_scheduled_on(habit, hari_ini)
        selesai = habit_service.is_completed(self.user_id, habit["id"])
        streak = habit_service.get_streak(self.user_id, habit["id"])
        warna = category_color(habit["category"])

        card = ctk.CTkFrame(self.list_frame, corner_radius=10, fg_color=SURFACE)
        card.pack(fill="x", pady=4)
        card.grid_columnconfigure(1, weight=1)

        # Garis warna di tepi kiri. height=10 WAJIB diisi kecil: tinggi bawaan
        # CTkFrame adalah 200, dan itu akan memaksa seluruh kartu menjadi tinggi.
        ctk.CTkFrame(card, width=5, height=10, corner_radius=3, fg_color=warna).grid(
            row=0, column=0, sticky="ns", padx=(8, 0), pady=8)

        # Kiri: kotak centang + nama + (label kategori, jadwal)
        kiri = ctk.CTkFrame(card, fg_color="transparent")
        kiri.grid(row=0, column=1, sticky="w", padx=10, pady=8)
        var = ctk.BooleanVar(value=selesai)
        kotak = ctk.CTkCheckBox(
            kiri, text=habit["name"], variable=var, text_color=TEXT,
            fg_color=warna, hover_color=warna, border_color=warna,
            checkbox_width=20, checkbox_height=20,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=lambda h=habit, v=var: self._toggle(h, v),
        )
        if not terjadwal and not selesai:
            kotak.configure(state="disabled")       # hari libur: tidak bisa dicentang
        kotak.pack(anchor="w")

        info = ctk.CTkFrame(kiri, fg_color="transparent")
        info.pack(anchor="w", padx=(28, 0), pady=(2, 0))
        category_chip(info, habit["category"]).pack(side="left")
        keterangan = habit_service.describe_schedule(habit)
        if not terjadwal:
            keterangan += "  ·  Libur hari ini"
        if habit["schedule_type"] == "weekly_target":
            tercapai, target = habit_service.weekly_progress(self.user_id, habit)
            keterangan += f"  ·  Minggu ini {tercapai}/{target}"
        ctk.CTkLabel(info, text=keterangan, text_color=TEXT_SECONDARY,
                     font=ctk.CTkFont(size=11)).pack(side="left", padx=6)

        # Tengah: streak
        teks_streak = (f"🔥 {streak['current']} {streak['unit']}"
                       f"  (terbaik {streak['longest']})")
        ctk.CTkLabel(card, text=teks_streak, text_color=TEXT,
                     font=ctk.CTkFont(size=12)).grid(row=0, column=2, padx=10)

        # Kanan: tombol Ubah dan Hapus
        tombol = ctk.CTkFrame(card, fg_color="transparent")
        tombol.grid(row=0, column=3, padx=(0, 12))
        ctk.CTkButton(
            tombol, text="Ubah", width=54, height=26, fg_color="transparent",
            border_width=1, text_color=TEXT, hover_color=HOVER,
            font=ctk.CTkFont(size=12),
            command=lambda h=habit: self._open_form(h),
        ).pack(side="left", padx=(0, 5))
        ctk.CTkButton(
            tombol, text="Hapus", width=54, height=26, fg_color="transparent",
            border_width=1, border_color=DANGER, text_color=DANGER, hover_color=HOVER,
            font=ctk.CTkFont(size=12),
            command=lambda h=habit: self._ask_delete(h),
        ).pack(side="left")

    # ---------- Aksi ----------
    def _toggle(self, habit, var):
        pesan = []
        try:
            if var.get():
                # Langkah centang + tantangan + lencana ditulis sekali di progress_service
                pesan = progress_service.complete_with_rewards(self.user_id, habit["id"])
            else:
                progress_service.undo_completion(self.user_id, habit["id"])
        except ValueError as error:
            self.message_label.configure(text=str(error))
            return
        # Tunda sebentar: kotak centang tidak boleh dihapus saat masih menjalankan perintahnya
        self.after(10, lambda: self._after_toggle(pesan))
    def _after_toggle(self, pesan):
        self._refresh()
        if pesan:
            InfoDialog(self, title="Pencapaian baru!", message="\n".join(pesan))
    def _open_form(self, habit=None):
        HabitFormDialog(self, self.user_id, on_saved=self._refresh, habit=habit)

    def _ask_delete(self, habit):
        ConfirmDialog(
            self, title="Hapus Kebiasaan",
            message=f"Kebiasaan \"{habit['name']}\" dan seluruh riwayat "
                    "penyelesaiannya akan dihapus permanen. Lanjutkan?",
            confirm_text="Ya, Hapus", danger=True,
            on_confirm=lambda habit_id=habit["id"]: self._delete(habit_id),
        )

    def _delete(self, habit_id):
        try:
            habit_service.delete_habit(self.user_id, habit_id)
        except ValueError as error:
            self.message_label.configure(text=str(error))
            return
        self._refresh()