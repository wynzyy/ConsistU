import customtkinter as ctk

from components.challenge_form import ChallengeStartDialog
from components.dialogs import InfoDialog
from modules.achievements import format_tanggal
from services import challenge_service, habit_service, session_service
from services.theme_service import (BG, PRIMARY, SUCCESS, SURFACE, TEXT,
                                    TEXT_SECONDARY)

DANGER_COLOR = "#DC2626"
LEVEL_COLORS = {"Pemula": "#059669", "Menengah": "#D97706", "Lanjutan": "#DC2626"}
ICONS = {7: "🌱", 30: "🏗️", 100: "👑"}


class ChallengesFrame(ctk.CTkScrollableFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color=BG)
        self.app = app
        self.user_id = session_service.get_user_id()

        ctk.CTkLabel(
            self, text="Challenges", text_color=TEXT,
            font=ctk.CTkFont(size=28, weight="bold"),
        ).pack(anchor="w", padx=30, pady=(24, 2))
        ctk.CTkLabel(
            self, text_color=TEXT_SECONDARY, font=ctk.CTkFont(size=14),
            text="Capai target berturut-turut. Progres dihitung dari catatan "
                 "kebiasaanmu yang sebenarnya.",
        ).pack(anchor="w", padx=30)

        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.pack(fill="x")

        # Perbarui status dari data terbaru dulu (bisa menemukan tantangan yang gagal/selesai)
        kejadian = challenge_service.sync_challenges(self.user_id)
        self._build()
        if kejadian:
            self.after(200, lambda: InfoDialog(
                self, title="Kabar tantangan",
                message="\n".join(challenge_service.event_lines(kejadian))))

    # ---------- Memuat ulang tampilan ----------
    def _reload(self):
        challenge_service.sync_challenges(self.user_id)   # hari ini mungkin sudah terpenuhi
        self._build()

    def _build(self):
        for widget in self.body.winfo_children():
            widget.destroy()
        runs = challenge_service.get_challenges(self.user_id)
        any_active = any(r["status"] == "active" for r in runs)
        for program in challenge_service.get_programs():
            punya_program = [r for r in runs if r["days"] == program["days"]]
            aktif = next((r for r in punya_program if r["status"] == "active"), None)
            terakhir = punya_program[0] if punya_program else None
            prerequisite = program.get("prerequisite")
            prerequisite_done = (prerequisite is None or any(
                r["days"] == prerequisite and r["status"] == "completed" for r in runs))
            self._build_program_card(program, aktif, terakhir, prerequisite_done, any_active)
        self._build_history(runs)

    # ---------- Kartu program ----------
    def _build_program_card(self, program, aktif, terakhir, prerequisite_done, any_active):
        card = ctk.CTkFrame(self.body, corner_radius=12, fg_color=SURFACE,
                            border_width=2, border_color=PRIMARY if aktif else ("#CBD5E1", "#334155"))
        card.pack(fill="x", padx=30, pady=8)

        atas = ctk.CTkFrame(card, fg_color="transparent")
        atas.pack(fill="x", padx=20, pady=(16, 2))
        ctk.CTkLabel(atas, text=ICONS[program["days"]],
                     font=ctk.CTkFont(size=28)).pack(side="left")
        ctk.CTkLabel(atas, text=program["name"], text_color=TEXT,
                     font=ctk.CTkFont(size=18, weight="bold")).pack(side="left", padx=10)
        ctk.CTkLabel(
            atas, text=f" {program['level']} ", text_color="white", corner_radius=8,
            fg_color=LEVEL_COLORS[program["level"]], height=20,
            font=ctk.CTkFont(size=11, weight="bold"),
        ).pack(side="left")

        ctk.CTkLabel(
            card, text_color=TEXT_SECONDARY, font=ctk.CTkFont(size=12),
            text=f"Target: {program['days']} hari berturut-turut   •   "
                 f"Hadiah: lencana {program['badge_name']} (+{program['bonus_points']} poin)",
        ).pack(anchor="w", padx=20)

        if aktif:
            self._build_active(card, program, aktif)
        else:
            self._build_idle(card, program, terakhir, prerequisite_done, any_active)

    def _build_active(self, card, program, run):
        target = program["days"]
        bar = ctk.CTkProgressBar(card, height=10)
        bar.set(min(1, run["total_progress"] / target))
        bar.pack(fill="x", padx=20, pady=(12, 4))
        ctk.CTkLabel(
            card, text_color=TEXT, font=ctk.CTkFont(size=13, weight="bold"),
            text=f"{run['total_progress']} / {target} hari   •   dimulai "
                 f"{format_tanggal(run['start_date'])}",
        ).pack(anchor="w", padx=20)
        ctk.CTkLabel(
            card, text_color=TEXT_SECONDARY, font=ctk.CTkFont(size=12),
            text="Kebiasaan: " + (", ".join(run["habit_names"]) or "-"),
            wraplength=640, justify="left",
        ).pack(anchor="w", padx=20, pady=(2, 0))

        items = run["today_items"]
        if items:
            selesai = sum(1 for item in items if item["done"])
            baris = "   ".join(("✅ " if i["done"] else "⬜ ") + i["name"] for i in items)
            teks = f"Hari ini: {selesai} dari {len(items)} kebiasaan wajib selesai\n{baris}"
        else:
            teks = "Hari ini tidak ada kebiasaan wajib (hari libur tantangan)."
        ctk.CTkLabel(
            card, text=teks, text_color=TEXT_SECONDARY, wraplength=640,
            justify="left", font=ctk.CTkFont(size=12),
        ).pack(anchor="w", padx=20, pady=(6, 16))

    def _build_idle(self, card, program, terakhir, prerequisite_done, any_active):
        days = program["days"]
        if not prerequisite_done:
            prerequisite = 7 if days == 30 else 30
            teks = f"🔒 Selesaikan tantangan {prerequisite} hari terlebih dahulu."
            warna = TEXT_SECONDARY
            tombol = None
        elif any_active:
            teks, warna, tombol = "Selesaikan tantangan aktif sebelum memulai tahap lain.", TEXT_SECONDARY, None
        elif terakhir is None:
            teks, warna = "Belum pernah dimulai.", TEXT_SECONDARY
            tombol = "Mulai Tantangan" if days == 7 else f"Lanjutkan ke {days} hari"
        elif terakhir["status"] == "completed":
            teks = f"✅ Terakhir selesai {format_tanggal(terakhir['end_date'])}."
            warna = SUCCESS
            tombol = "Mulai Lagi" if days == 7 else f"Lanjutkan ke {days} hari"
        else:
            teks = (f"❌ Terakhir gagal pada {format_tanggal(terakhir['end_date'])} "
                    f"(progres {terakhir['total_progress']}/{days}).")
            warna = DANGER_COLOR
            tombol = "Mulai Lagi" if days == 7 else f"Ulangi tahap {days} hari"

        baris = ctk.CTkFrame(card, fg_color="transparent")
        baris.pack(fill="x", padx=20, pady=(10, 16))
        ctk.CTkLabel(baris, text=teks, text_color=warna,
                     font=ctk.CTkFont(size=12)).pack(side="left")
        if tombol:
            if days == 7:
                action = lambda p=program: ChallengeStartDialog(
                    self, self.user_id, p, on_started=self._reload)
            else:
                action = lambda d=days: self._start_next_stage(d)
            ctk.CTkButton(baris, text=tombol, width=160, command=action).pack(side="right")

    def _start_next_stage(self, days):
        try:
            challenge_service.start_challenge(self.user_id, days)
        except ValueError as error:
            InfoDialog(self, title="Tantangan belum dapat dimulai", message=str(error))
            return
        self._reload()

    def _habit_ids_of(self, run):
        nama = set(run["habit_names"])
        return [h["id"] for h in habit_service.get_habits(self.user_id) if h["name"] in nama]

    # ---------- Riwayat ----------
    def _build_history(self, runs):
        selesai = [r for r in runs if r["status"] != "active"][:10]
        ctk.CTkLabel(
            self.body, text="Riwayat Tantangan", text_color=TEXT,
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(anchor="w", padx=30, pady=(18, 4))
        if not selesai:
            ctk.CTkLabel(
                self.body, text="Belum ada tantangan yang selesai atau gagal.",
                text_color=TEXT_SECONDARY, font=ctk.CTkFont(size=13),
            ).pack(anchor="w", padx=30, pady=(0, 20))
            return
        for run in selesai:
            ok = run["status"] == "completed"
            teks = (f"{'✅' if ok else '❌'}  {run['program']}   •   "
                    f"{format_tanggal(run['start_date'])} - {format_tanggal(run['end_date'])}"
                    f"   •   {run['total_progress']}/{run['days']} hari   •   "
                    f"{'Selesai' if ok else 'Gagal'}")
            ctk.CTkLabel(
                self.body, text=teks, text_color=TEXT_SECONDARY,
                font=ctk.CTkFont(size=12),
            ).pack(anchor="w", padx=30, pady=2)
        ctk.CTkLabel(self.body, text="").pack(pady=6)
