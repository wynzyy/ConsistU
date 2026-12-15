# ConsistU

**Build Habits. Track Progress. Stay Consistent.**

ConsistU adalah aplikasi desktop *Habit Tracker* dan *Personal Growth* yang membantu pengguna
membangun kebiasaan positif, menjaga konsistensi, mencatat refleksi diri, dan mengelola keuangan
sederhana. Aplikasi berjalan **sepenuhnya offline**; semua data disimpan di komputer sendiri.

Proyek mata kuliah Pemrograman Dasar, Program Studi S1 Sains Data.

## Fitur

| Area | Isi |
|---|---|
| **Akun lokal** | Registrasi, login, logout, ganti kata sandi, hapus akun (dengan konfirmasi). Data tiap akun terpisah. |
| **Onboarding** | Wizard 3 langkah (profil dan tema, tujuan, kebiasaan pertama), hanya muncul sekali. |
| **Habit Tracker** | Tambah/ubah/hapus kebiasaan, 4 jenis jadwal (setiap hari, hari tertentu, target mingguan, setiap N hari), kategori berwarna, centang harian tanpa catatan ganda. |
| **Streak** | Streak saat ini dan terpanjang per kebiasaan, dihitung dari jadwal. Hari libur tidak memutus streak. |
| **Habit Calendar** | Kalender bulanan, indikator hari selesai (hijau penuh, oranye sebagian), ringkasan per tanggal. |
| **Gamification** | Poin dan level, 7 lencana, Tantangan bertahap 7 → 30 → 100 hari (Pemula, Menengah, Lanjutan). |
| **Analytics** | Penyelesaian harian/mingguan/bulanan, streak keseluruhan, peringkat konsistensi per kebiasaan, grafik Matplotlib. |
| **Daily Journal** | Judul, isi bebas, dan 5 bagian refleksi opsional; pencarian dan filter bagian. |
| **Financial Tracker** | Pemasukan/pengeluaran, saldo, filter bulan/jenis/kategori, ringkasan bulanan, dua grafik. |
| **Dashboard** | Ringkasan semua fitur; kebiasaan hari ini bisa dicentang langsung. |
| **Tampilan** | Tema biru-putih, mode terang dan gelap (disimpan per akun). |

## Teknologi

- Python (diuji pada 3.12)
- CustomTkinter (antarmuka), SQLite3 (database), Matplotlib (grafik)
- Pustaka bawaan: `hashlib`, `hmac`, `secrets` (keamanan kata sandi), `datetime`, `calendar`

## Cara menjalankan

```bash
# 1. Buat dan aktifkan lingkungan virtual
python -m venv venv
venv\Scripts\activate            # Windows
# source venv/bin/activate       # macOS / Linux

# 2. Pasang pustaka
pip install -r requirements.txt

# 3. Jalankan
python main.py
```

Saat pertama dibuka, database `data/consistu.db` dibuat otomatis. Daftar akun baru, lalu ikuti onboarding.
Setiap kali aplikasi dibuka, perubahan struktur database yang belum diterapkan dijalankan otomatis
(data lama tidak pernah dihapus atau ditimpa).

## Menjalankan tes

```bash
python run_tests.py              # semua tes (430 pemeriksaan)
python run_tests.py habit        # hanya file tes yang namanya memuat "habit"
python -m tests.test_habit       # satu file langsung, dengan rincian tiap pemeriksaan
```

`run_tests.py` menjalankan setiap file tes pada **database sementara yang dibuat dari nol**, sehingga
data aslimu di `data/consistu.db` tidak tersentuh, dan setiap tes sekaligus menguji bahwa seluruh
migrasi berjalan benar dari kondisi kosong. Tes langsung (`python -m tests.test_...`) memakai database asli
dan hanya menyentuh akun uji bernama `tes_...`.

`tests/test_integration.py` adalah tes akhir lintas fitur: struktur database, pemisahan data antar akun
di seluruh tabel (termasuk percobaan mengubah data akun lain), penghapusan akun sampai bersih,
dan upgrade dari database versi lama.

## Struktur proyek

```
ConsistU/
├── main.py                 # titik masuk: jendela utama dan perpindahan halaman
├── run_tests.py            # menjalankan semua tes pada database sementara
├── requirements.txt
├── database/
│   ├── db.py               # koneksi SQLite (foreign key aktif) dan pelaksana migrasi
│   ├── schema.sql          # tabel dasar
│   └── migrations/         # 001-007: perubahan struktur bernomor, dijalankan otomatis
├── services/               # LOGIKA: aturan, hitungan, validasi, akses database
│   ├── auth_service.py         # registrasi, login, ganti sandi, hapus akun
│   ├── session_service.py      # siapa yang sedang login
│   ├── profile_service.py      # profil, pengaturan, onboarding
│   ├── theme_service.py        # tema dan palet warna
│   ├── habit_service.py        # kebiasaan, jadwal, pencatatan, streak, ringkasan harian/bulanan
│   ├── points_service.py       # poin dan level
│   ├── achievement_service.py  # lencana
│   ├── challenge_service.py    # Streak Challenge
│   ├── progress_service.py     # aksi bersama "centang + hadiah"
│   ├── analytics_service.py    # statistik dan peringkat
│   ├── journal_service.py      # Daily Journal
│   ├── finance_service.py      # Financial Tracker
│   └── dashboard_service.py    # pengumpul data untuk dashboard
├── modules/                # TAMPILAN: satu file satu halaman
│   ├── login.py  register.py  onboarding.py  settings.py
│   ├── dashboard.py  habit.py  calendar.py  challenges.py
│   └── achievements.py  analytics.py  journal.py  finance.py
├── components/             # potongan tampilan yang dipakai ulang
│   ├── layout.py  sidebar.py  navbar.py  cards.py  dialogs.py  charts.py
│   └── habit_form.py  challenge_form.py  transaction_form.py
├── docs/PRESENTASI.md      # bahan presentasi proyek
└── data/                   # database lokal (dibuat otomatis, jangan dibagikan)
```

## Arsitektur: tiga lapisan

```
 Tampilan (modules/, components/)  →  Layanan (services/)  →  Database (database/, SQLite)
  menggambar dan menerima klik        aturan, hitungan, validasi    penyimpanan
```

Aturan utama: **tampilan tidak pernah menulis SQL dan tidak menghitung angka sendiri**. Tampilan memanggil
layanan, layanan yang berbicara dengan database. Contoh alur saat sebuah kebiasaan dicentang:

1. `modules/habit.py` (atau dashboard) menerima klik pada kotak centang.
2. Memanggil `progress_service.complete_with_rewards(user_id, habit_id)`.
3. Layanan mencatat penyelesaian dan poin dalam satu transaksi database, lalu memeriksa tantangan dan lencana.
4. Tampilan menggambar ulang dari database dan menampilkan dialog jika ada pencapaian baru.

Karena semua halaman membaca dari layanan yang sama, angka di Dashboard, Calendar, Analytics, dan My Habits
selalu konsisten.

## Database

13 tabel, semuanya punya `user_id` (kecuali `users` dan `achievements`, definisi lencana yang sama untuk semua).

| Tabel | Isi |
|---|---|
| `users`, `user_profile`, `user_settings` | Akun (hash sandi), profil, tema dan status onboarding |
| `habits`, `habit_logs` | Kebiasaan dan riwayat penyelesaian (satu catatan per kebiasaan per tanggal) |
| `user_points` | Riwayat poin, terikat ke catatan penyelesaian atau lencana/tantangan |
| `achievements`, `user_achievements` | Definisi lencana, dan lencana yang sudah diperoleh |
| `challenges`, `challenge_habits`, `challenge_logs` | Streak Challenge, kebiasaan di dalamnya, dan progres harian |
| `journal_entries` | Entri jurnal |
| `transactions` | Pemasukan dan pengeluaran (nominal bilangan bulat rupiah) |

**Menambah perubahan struktur:** buat file baru `database/migrations/007_nama.sql` berisi `BEGIN; ... PRAGMA user_version = 7; COMMIT;`.
Jangan mengubah `schema.sql` atau migrasi lama yang sudah dipakai. Migrasi dijalankan otomatis saat aplikasi dibuka.

## Keamanan dan privasi

- Kata sandi disimpan sebagai hash **PBKDF2-HMAC-SHA256** dengan **salt acak unik** per akun (600.000 iterasi) dan
  dibandingkan dengan `hmac.compare_digest`. Kata sandi asli tidak pernah disimpan atau dicetak.
- Semua query memakai **parameter** (`?`), tidak pernah menyambung teks dari pengguna ke SQL.
- **Pemisahan data:** setiap query data pribadi dibatasi `user_id` dari sesi login. Ini bukan sekadar menyembunyikan
  tampilan; layanan sendiri menolak mengubah data milik akun lain (dibuktikan di `tests/test_integration.py`).
- Foreign key SQLite aktif di setiap koneksi. Menghapus akun menghapus seluruh datanya (`ON DELETE CASCADE`) dan hanya data akun itu.
- Tindakan penting (logout, hapus kebiasaan/jurnal/transaksi/akun) memakai dialog konfirmasi.

## Aturan inti

- **Waktu lokal:** semua tanggal dan jam memakai waktu komputer, konsisten di seluruh aplikasi.
- **Streak:** dihitung dari hari yang dijadwalkan; hari libur tidak memutus; hari ini yang belum selesai belum dianggap terlewat.
  Target mingguan dihitung per minggu (Senin-Minggu). Jika jadwal berubah, streak dihitung dari hari perubahan; riwayat tetap tersimpan.
- **Poin:** 10 poin per penyelesaian yang valid (hari itu terjadwal). Satu hari-satu kebiasaan hanya sekali.
  Poin terikat ke catatan penyelesaian: dibatalkan atau dihapus, poinnya ikut hilang. Level naik setiap 100 poin.
- **Lencana:** Getting Started, Consistency Builder, Consistency Master (hadiah tantangan 7/30/100 hari, bonus 30/150/300 poin),
  First Week (7 hari berbeda, 50), Early Bird (sebelum 07.00 pada 5 hari berbeda, 50), Goal Crusher (target harian pribadi di 5 hari berbeda, 75),
  Dedicated Learner (20 penyelesaian kategori Education, 100). Setiap lencana diberikan sekali.
- **Tantangan bertahap:** 7 hari (Pemula) membuka 30 hari (Menengah), lalu 30 hari membuka 100 hari (Lanjutan).
  Tahap berikutnya mewarisi kebiasaan dan progres tahap sebelumnya. Hari wajib yang terlewat selama jeda memutus rantai
  dan membuat tahap baru dimulai dari 0; tahap yang sudah terbuka tetap terbuka. Hanya satu tantangan baru yang dapat aktif
  pada satu waktu. Lencana dan bonus tiap tahap diberikan satu kali.
- **Evaluasi tantangan:** progres bertambah ketika semua kebiasaan wajib hari itu selesai; melewatkan hari wajib menggagalkan
  tahap aktif (bisa diulang); hari tanpa kewajiban dilewati. Tantangan hanya membaca data kebiasaan, tidak mengubahnya.
- **Analytics:** target harian = kebiasaan wajib hari itu. Target mingguan dan penyelesaian di luar jadwal dicatat tetapi tidak menaikkan persentase harian.
- **Keuangan:** nominal bilangan bulat rupiah; saldo = total pemasukan - total pengeluaran dan boleh negatif.

## Di luar cakupan (sengaja tidak dibuat)

Reminder, Focus Timer, sinkronisasi cloud, login akun eksternal, integrasi layanan pihak ketiga, fitur sosial antar pengguna,
anggaran/batas pengeluaran, dan transaksi berulang.

## Menambah halaman baru

1. Buat `services/xxx_service.py` untuk logikanya, dan tes di `tests/test_xxx.py`.
2. Buat `modules/xxx.py` berisi kelas halaman (menerima `parent` dan `app`, hanya memanggil layanan).
3. Daftarkan di `PAGES` dalam `components/layout.py`; menu sidebar yang sesuai otomatis aktif.


## Dosen Pengampu: Sabrina Amelialevi, S.Kom., M.Kom.
## Anggota Kelompok:
1. Erwin Apriansyah 26031554060
2. Dwimas Gangsar Syahbani 26031554020
