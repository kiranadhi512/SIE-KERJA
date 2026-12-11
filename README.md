# SIE – Dashboard Intelijen Ekonomi Ketenagakerjaan (prototipe)

Dashboard Streamlit untuk proyek Intelijen Ekonomi Kelompok 4 (F7A5). Tata letaknya mengikuti wireframe Minggu 9: judul, empat tab (Ringkasan Nasional, Tren & Provinsi, Pasar & Kompetitor, Hasil Intelijen & Rekomendasi), filter, KPI, grafik, dan Catatan Intelijen. Semua angka dibaca dari folder `data/`.

## Menjalankan di VS Code
1. Ekstrak zip, lalu **File > Open Folder** dan pilih folder `sie_app`.
2. Pasang ekstensi **Python** (Microsoft) bila belum ada.
3. Buka terminal (**Ctrl + `**) dan buat lingkungan virtual:
   ```
   python -m venv .venv
   .venv\Scripts\\activate          # Windows
   source .venv/bin/activate        # macOS / Linux
   pip install -r requirements.txt
   ```
4. Pilih interpreter `.venv` (Ctrl+Shift+P > *Python: Select Interpreter*).
5. Jalankan: `streamlit run app.py` di terminal, atau tekan **F5** (konfigurasi "Jalankan dashboard SIE" sudah ada di `.vscode/launch.json`).
6. Buka http://localhost:8501 bila browser tidak terbuka sendiri. Hentikan dengan Ctrl+C.

Bila `pip` atau `streamlit` tidak dikenali, pakai `python -m pip install -r requirements.txt` dan `python -m streamlit run app.py`.

## Struktur folder
```
sie_app/
├── app.py            tampilan dashboard (4 tab)
├── ui.py             komponen HTML/CSS (kartu, KPI, matriks, lencana)
├── sie_data.py       memuat dan menghitung data; Catatan Intelijen; rekomendasi; PDF
├── data/             CSV bersih Minggu 4, hasil regresi Minggu 6, Karirhub dan kompetitor Minggu 7
├── db/               opsi MySQL / SQLite (schema.sql, load_data.py, koneksi.py)
├── .streamlit/       tema warna
└── .vscode/          konfigurasi F5
```

## Catatan data
- Data statis (bukan data langsung). Data TPT sampai Februari 2026; Karirhub hanya nasional tahun 2025.
- Kenaikan UMP dihitung ulang dari UMP (kosong bila UMP salah satu tahun kosong).
- Hasil regresi dibaca dari `hasil_regresi_minggu6.csv`, tidak dihitung di aplikasi.
- Hubungan antarindikator adalah asosiasi, bukan sebab-akibat. Tidak ada prediksi.
- Rekomendasi adalah pertimbangan analis yang ditautkan ke Catatan Intelijen; perlu validasi.

## Memakai MySQL (opsional)
Secara bawaan aplikasi membaca CSV. Untuk MySQL:
1. Pasang MySQL 8 (atau XAMPP) dan jalankan servernya.
2. Atur koneksi di terminal yang sama dengan aplikasi. Windows CMD:
   ```
   set SIE_SUMBER=mysql
   set SIE_DB_USER=root
   set SIE_DB_PASSWORD=isi_password
   ```
   PowerShell: `$env:SIE_SUMBER="mysql"` dan seterusnya. Nilai bawaan: host localhost, port 3306, database `sie`.
3. `python db/load_data.py` membuat database `sie`, 8 tabel sesuai ERD, dan mengisinya dari `data/`.
4. `streamlit run app.py`.

Tanpa server: `SIE_SUMBER=sqlite` (berkas `db/sie.sqlite`), skema yang sama.

## Fitur interaktif (v2)
- Navigasi halaman memakai pilihan horizontal, sehingga tombol "Buka ..." dapat berpindah halaman dan mengisi filter.
- Ringkasan: panel "Profil cepat provinsi" (pilih provinsi, lihat TPT, PDRB, UMP, lalu buka tren atau catatannya), provinsi dengan perubahan TPT terbesar, panduan istilah, dan kalimat "arti angka".
- Pasar: pilih platform untuk melihat detail, lalu bagian "Rekomendasi platform lowongan" menyaring platform menurut profil pencari kerja dan membuka situsnya. Ubah daftar dan URL di data/platform_lowongan.csv.
- Hasil Intelijen: tombol "Buka grafik terkait" pada tiap catatan.
- Catatan: filter di halaman yang tidak sedang dibuka akan kembali ke bawaan saat Anda pindah halaman.

## Akun (sign up / sign in)
Dashboard meminta masuk. Akun disimpan di `db/auth.sqlite` (dibuat otomatis, independen dari MySQL/CSV) dengan sandi di-hash scrypt + garam. Peran: Pencari kerja, Mahasiswa / peneliti, Pemda / analis. Pencari kerja langsung diarahkan ke halaman Pasar; provinsi favorit dipakai sebagai pilihan awal. Ini untuk demo kelas, bukan produksi: tanpa verifikasi email dan tanpa lupa sandi. Jangan commit `db/auth.sqlite` ke repositori.

## Halaman tambahan
- **Bandingkan Provinsi**: dua provinsi dan satu tahun berdampingan, dengan grafik tren TPT dan tombol ke Tren & Provinsi.
- **Tentang & Metodologi**: tujuan, sumber, cara hitung, batasan, dan form "Laporkan data keliru" (tersimpan di tabel `umpan_balik` pada `db/auth.sqlite`).

## Pemeriksaan data saat dimuat
`validasi.py` memeriksa tiap CSV: berkas ada dan terbaca, kolom wajib lengkap, kolom angka benar-benar angka, nilai dalam rentang wajar, duplikat, dan nilai kosong. Galat pada berkas yang dipakai menghentikan aplikasi dengan pesan jelas; peringatan hanya ditampilkan. Hasilnya terlihat di halaman Tentang & Metodologi.

## Halaman Unggah & Periksa Data
Unggah CSV (kolom wajib `provinsi` dan `tpt_persen`); aplikasi menampilkan jumlah baris/kolom, pratinjau, hasil pemeriksaan, grafik 10 provinsi teratas, dan ringkasan deskriptif. Contoh file valid dan tidak valid ada di `data/contoh/` dan dapat diunduh dari halaman itu. File unggahan tidak disimpan.

## Halaman Dukungan Keputusan (Minggu 12)
Weighted Sum Model (WSM) untuk memprioritaskan provinsi pada program pilot pelatihan dan penempatan kerja. Logika ada di `keputusan.py` (tanpa Streamlit): kriteria C1–C4 dari `dataset_terintegrasi_provinsi_tahun.csv`, normalisasi rasio (benefit: x/max, cost: min/x), skor V = Σ w·r. Halaman menampilkan peringkat, kontribusi kriteria, uji sensitivitas lima skenario bobot, simulasi bobot acak, matriks keputusan, dan keterbatasan. Bobot adalah asumsi ilustratif yang dapat diubah pengguna.
Menghitung ulang di terminal: `python -c "import keputusan as k, pandas as pd; d=pd.read_csv('data/dataset_terintegrasi_provinsi_tahun.csv'); X=k.matriks(d,k.kandidat(d,2025,5),2025); print(k.hitung(X,{c:v['bobot'] for c,v in k.KRITERIA.items()}))"`
