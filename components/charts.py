from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter, MaxNLocator

from services.finance_service import format_rupiah
from services.theme_service import (EXPENSE_COLOR, INCOME_COLOR, category_color,
                                    finance_color)
PALETTES = {
    False: {"bg": "#FFFFFF", "text": "#1E293B", "muted": "#64748B",
            "grid": "#E2E8F0", "primary": "#2563EB", "soft": "#BFDBFE"},
    True:  {"bg": "#1E293B", "text": "#F8FAFC", "muted": "#94A3B8",
            "grid": "#334155", "primary": "#3B82F6", "soft": "#475569"},
}


def _new_figure(dark, title, width=4.4, height=2.8):
    warna = PALETTES[bool(dark)]
    fig = Figure(figsize=(width, height), dpi=100, facecolor=warna["bg"])
    ax = fig.add_subplot(111)
    ax.set_facecolor(warna["bg"])
    ax.set_title(title, loc="left", fontsize=10, fontweight="bold", color=warna["text"])
    for sisi in ("top", "right"):
        ax.spines[sisi].set_visible(False)
    for sisi in ("left", "bottom"):
        ax.spines[sisi].set_color(warna["grid"])
    ax.tick_params(colors=warna["muted"], labelsize=8, length=0)
    return fig, ax, warna


def _empty(fig, ax, warna, pesan="Belum ada data untuk ditampilkan"):
    ax.set_axis_off()
    ax.text(0.5, 0.5, pesan, ha="center", va="center", fontsize=9,
            color=warna["muted"], transform=ax.transAxes)
    return fig


def _label_x(ax, labels, warna):
    langkah = max(1, len(labels) // 6)
    posisi = list(range(0, len(labels), langkah))
    ax.set_xticks(posisi)
    ax.set_xticklabels([labels[i] for i in posisi])


def rate_line_figure(labels, rates, dark=False, title="Tingkat penyelesaian"):
    fig, ax, warna = _new_figure(dark, title)
    nilai = [r * 100 if r is not None else float("nan") for r in rates]
    if not labels or all(r is None for r in rates):
        return _empty(fig, ax, warna, "Belum ada target pada periode ini")

    x = list(range(len(nilai)))
    ax.plot(x, nilai, color=warna["primary"], linewidth=2, marker="o", markersize=3.5)
    ax.fill_between(x, nilai, color=warna["primary"], alpha=0.12)
    ax.set_ylim(0, 108)
    ax.set_yticks([0, 50, 100])
    ax.set_yticklabels(["0%", "50%", "100%"])
    ax.grid(axis="y", color=warna["grid"], linewidth=0.8)
    ax.set_axisbelow(True)
    _label_x(ax, labels, warna)
    fig.tight_layout(pad=1.0)
    return fig

def target_vs_done_figure(labels, totals, dones, dark=False,
                          title="Target vs pencapaian"):
    fig, ax, warna = _new_figure(dark, title)
    if not labels or not any(totals):
        return _empty(fig, ax, warna, "Belum ada target pada periode ini")

    x = list(range(len(labels)))
    ax.bar([i - 0.2 for i in x], totals, width=0.4, color=warna["soft"], label="Target")
    ax.bar([i + 0.2 for i in x], dones, width=0.4, color=warna["primary"], label="Selesai")
    ax.yaxis.set_major_locator(MaxNLocator(integer=True, nbins=4))
    ax.grid(axis="y", color=warna["grid"], linewidth=0.8)
    ax.set_axisbelow(True)
    _label_x(ax, labels, warna)
    ax.set_ylim(0, max(totals) * 1.15)          # sedikit ruang di atas batang tertinggi
    # Legenda ditaruh di atas area grafik (sejajar judul) agar tidak menimpa batang
    legenda = ax.legend(loc="lower right", bbox_to_anchor=(1.0, 1.0), fontsize=8,
                        frameon=False, ncol=2, borderaxespad=0.2)
    for teks in legenda.get_texts():
        teks.set_color(warna["muted"])
    fig.tight_layout(pad=1.0)
    return fig

def habit_rates_figure(items, dark=False, title="Konsistensi per kebiasaan"):
    ada = [i for i in items if i["rate"] is not None]
    tinggi = max(2.2, 0.42 * len(ada) + 0.9)
    fig, ax, warna = _new_figure(dark, title, width=8.8, height=tinggi)
    if not ada:
        return _empty(fig, ax, warna, "Belum ada kebiasaan dengan data pada periode ini")

    nama = [(i["habit"]["name"][:26] + "…") if len(i["habit"]["name"]) > 26
            else i["habit"]["name"] for i in ada]
    nilai = [i["rate"] * 100 for i in ada]
    ax.barh(range(len(ada)), nilai,
            color=[category_color(i["habit"]["category"]) for i in ada], height=0.62)
    ax.set_yticks(range(len(ada)))
    ax.set_yticklabels(nama, color=warna["text"], fontsize=9)
    ax.invert_yaxis()                        # yang paling konsisten di atas
    ax.set_xlim(0, 118)
    ax.set_xticks([0, 50, 100])
    ax.set_xticklabels(["0%", "50%", "100%"])
    ax.grid(axis="x", color=warna["grid"], linewidth=0.8)
    ax.set_axisbelow(True)
    for posisi, (n, item) in enumerate(zip(nilai, ada)):
        ax.text(n + 1.5, posisi, f"{n:.0f}%  ({item['done']:g}/{item['expected']:.0f} {item['unit']})",
                va="center", fontsize=8, color=warna["muted"])
    fig.tight_layout(pad=1.0)
    return fig

# ---------- Grafik keuangan (Financial Tracker) ----------
def _singkat(nilai):
    def angka(n):
        return f"{n:.1f}".rstrip("0").rstrip(".").replace(".", ",")
    if nilai >= 1_000_000_000:
        return angka(nilai / 1_000_000_000) + " M"
    if nilai >= 1_000_000:
        return angka(nilai / 1_000_000) + " jt"
    if nilai >= 1_000:
        return angka(nilai / 1_000) + " rb"
    return f"{nilai:g}"


def income_expense_figure(labels, incomes, expenses, dark=False,
                          title="Pemasukan vs pengeluaran"):
    fig, ax, warna = _new_figure(dark, title, width=8.8, height=2.8)
    if not labels or not (any(incomes) or any(expenses)):
        return _empty(fig, ax, warna, "Belum ada transaksi pada periode ini")

    x = list(range(len(labels)))
    ax.bar([i - 0.2 for i in x], incomes, width=0.4, color=INCOME_COLOR, label="Pemasukan")
    ax.bar([i + 0.2 for i in x], expenses, width=0.4, color=EXPENSE_COLOR, label="Pengeluaran")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.yaxis.set_major_locator(MaxNLocator(nbins=4, steps=[1, 2, 2.5, 5, 10]))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda nilai, _pos: _singkat(nilai)))
    ax.grid(axis="y", color=warna["grid"], linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_ylim(0, max(max(incomes), max(expenses)) * 1.15)
    legenda = ax.legend(loc="lower right", bbox_to_anchor=(1.0, 1.0), fontsize=8,
                        frameon=False, ncol=2, borderaxespad=0.2)
    for teks in legenda.get_texts():
        teks.set_color(warna["muted"])
    fig.tight_layout(pad=1.0)
    return fig


def expense_categories_figure(items, dark=False, title="Pengeluaran per kategori"):
    tinggi = max(2.2, 0.42 * len(items) + 0.9)
    fig, ax, warna = _new_figure(dark, title, width=8.8, height=tinggi)
    if not items:
        return _empty(fig, ax, warna, "Belum ada pengeluaran pada periode ini")

    nilai = [i["amount"] for i in items]
    ax.barh(range(len(items)), nilai, color=[finance_color(i["category"]) for i in items], height=0.62)
    ax.set_yticks(range(len(items)))
    ax.set_yticklabels([i["category"] for i in items], color=warna["text"], fontsize=9)
    ax.invert_yaxis()                                  # yang terbesar di atas
    ax.set_xlim(0, max(nilai) * 1.45)                  # ruang untuk tulisan nominal
    ax.xaxis.set_major_locator(MaxNLocator(nbins=4, steps=[1, 2, 2.5, 5, 10]))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _pos: _singkat(v)))
    ax.grid(axis="x", color=warna["grid"], linewidth=0.8)
    ax.set_axisbelow(True)
    for posisi, item in enumerate(items):
        ax.text(item["amount"] + max(nilai) * 0.02, posisi,
                f"{format_rupiah(item['amount'])}  ({item['share'] * 100:.0f}%)",
                va="center", fontsize=8, color=warna["muted"])
    fig.tight_layout(pad=1.0)
    return fig