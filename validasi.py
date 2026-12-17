"""Pemeriksaan berkas CSV saat dimuat: kolom wajib, tipe angka, rentang nilai, duplikat, nilai kosong.
Galat menghentikan aplikasi dengan pesan jelas; peringatan hanya ditampilkan (data tetap dipakai)."""
from pathlib import Path
import pandas as pd

DATA = Path(__file__).parent / "data"

# berkas: (kolom wajib, kolom angka, {kolom: (min, maks)}, kunci unik)
SKEMA = {
    "nasional_clean.csv": (["indikator", "tahun", "periode", "nilai"], ["tahun", "nilai"], {"nilai": (0, 100)}, ["indikator", "tahun", "periode"]),
    "tpt_provinsi_semesteran_clean.csv": (["provinsi", "tahun", "semester", "tpt_persen", "periode"], ["tahun", "tpt_persen"],
                                          {"tpt_persen": (0, 100)}, ["provinsi", "periode"]),
    "panel_provinsi_tahunan_2021_2025.csv": (["provinsi", "tahun", "tpt_feb", "tpt_agu", "tpt_rata2", "pdrb_growth_persen", "ump_rp"],
                                            ["tahun", "tpt_feb", "tpt_agu", "tpt_rata2", "pdrb_growth_persen", "ump_rp"],
                                            {"tpt_rata2": (0, 100), "ump_rp": (0, 1e8)}, ["provinsi", "tahun"]),
    "dataset_terintegrasi_provinsi_tahun.csv": (["provinsi", "tahun", "tpt_feb", "tpt_agu", "tpt_rata2", "pdrb_growth_persen", "ump_rp"],
                                                ["tahun", "tpt_feb", "tpt_agu", "tpt_rata2", "pdrb_growth_persen", "ump_rp"],
                                                {"tpt_rata2": (0, 100), "ump_rp": (0, 1e8)}, ["provinsi", "tahun"]),
    "pdrb_provinsi_clean.csv": (["provinsi", "pdrb_growth_persen", "tahun"], ["pdrb_growth_persen", "tahun"], {}, ["provinsi", "tahun"]),
    "ump_provinsi_clean.csv": (["provinsi", "tahun", "ump_rp"], ["tahun", "ump_rp"], {"ump_rp": (0, 1e8)}, ["provinsi", "tahun"]),
    "pengangguran_umur_clean.csv": (["golongan_umur", "tahun", "jumlah_pengangguran", "semester", "periode"], ["tahun", "jumlah_pengangguran"],
                                    {"jumlah_pengangguran": (0, 1e9)}, ["golongan_umur", "periode"]),
    "tpt_pendidikan_clean.csv": (["tingkat_pendidikan", "tpt_persen", "tahun"], ["tpt_persen", "tahun"], {"tpt_persen": (0, 100)},
                                 ["tingkat_pendidikan", "tahun"]),
    "hasil_regresi_minggu6.csv": (["model", "variabel", "koef", "se", "p", "n", "provinsi"], ["koef", "se", "p", "n"], {"p": (0, 1)}, []),
    "karirhub_2025.csv": (["periode", "lowongan", "pencari_kerja"], ["lowongan", "pencari_kerja"],
                          {"lowongan": (1, 1e9), "pencari_kerja": (0, 1e9)}, ["periode"]),
    "kompetitor.csv": (["pemain", "proksi_pangsa_pasar", "harga_kisaran", "produk_fitur", "jangkauan"], [], {}, ["pemain"]),
    "platform_lowongan.csv": (["pemain", "url", "profil", "alasan"], [], {}, ["pemain"]),
}


# berkas yang benar-benar dibaca aplikasi (mode CSV); galat pada berkas lain hanya ditampilkan, tidak menghentikan aplikasi
DIPAKAI = ["nasional_clean.csv", "tpt_provinsi_semesteran_clean.csv", "dataset_terintegrasi_provinsi_tahun.csv", "pengangguran_umur_clean.csv",
           "tpt_pendidikan_clean.csv", "hasil_regresi_minggu6.csv", "karirhub_2025.csv", "kompetitor.csv", "platform_lowongan.csv"]


def periksa_berkas(nama, folder=None):
    """Kembalikan dict: berkas, status (OK / Peringatan / Galat), baris, galat[], peringatan[]."""
    folder = Path(folder) if folder else DATA
    kolom, angka, rentang, kunci = SKEMA[nama]
    out = dict(berkas=nama, status="OK", baris=0, galat=[], peringatan=[], dipakai=nama in DIPAKAI)
    f = folder / nama
    if not f.exists():
        out["galat"].append("berkas tidak ditemukan")
    else:
        try:
            d = pd.read_csv(f)
        except Exception as ex:  # berkas rusak / bukan CSV
            d = None
            out["galat"].append(f"tidak dapat dibaca sebagai CSV ({type(ex).__name__})")
        if d is not None:
            out["baris"] = len(d)
            hilang = [c for c in kolom if c not in d.columns]
            if len(d) == 0:
                out["galat"].append("berkas kosong (0 baris)")
            if hilang:
                out["galat"].append("kolom wajib hilang: " + ", ".join(hilang))
            else:
                for c in angka:
                    num = pd.to_numeric(d[c], errors="coerce")
                    rusak = int((num.isna() & d[c].notna()).sum())
                    if rusak:
                        out["galat"].append(f"kolom '{c}' berisi {rusak} nilai bukan angka")
                    elif c in rentang:
                        lo, hi = rentang[c]
                        luar = int(((num < lo) | (num > hi)).sum())
                        if luar:
                            out["galat"].append(f"kolom '{c}' punya {luar} nilai di luar rentang {lo:g}–{hi:g}")
                for c in angka:
                    k = int(d[c].isna().sum())
                    if k:
                        out["peringatan"].append(f"{k} nilai kosong di '{c}' (ditampilkan kosong, tidak diisi pengganti)")
                if kunci and all(c in d.columns for c in kunci):
                    dup = int(d.duplicated(kunci).sum())
                    if dup:
                        out["peringatan"].append(f"{dup} baris duplikat menurut {', '.join(kunci)}")
                if nama == "platform_lowongan.csv":
                    salah = [u for u in d["url"].astype(str) if not u.startswith(("http://", "https://"))]
                    if salah:
                        out["galat"].append(f"{len(salah)} URL tidak diawali http:// atau https://")
    if out["galat"]:
        out["status"] = "Galat"
    elif out["peringatan"]:
        out["status"] = "Peringatan"
    return out


def periksa_semua(daftar=None, folder=None):
    return [periksa_berkas(n, folder) for n in (daftar or SKEMA)]


def galat_saja(hasil):
    """Galat yang menghentikan aplikasi: hanya pada berkas yang dipakai."""
    return [h for h in hasil if h["status"] == "Galat" and h["dipakai"]]


# ---------------------------------------------------------------- Unggahan pengguna
WAJIB_UNGGAH = ["provinsi", "tpt_persen"]


def periksa_unggahan(d, provinsi_dikenal=None):
    """Periksa DataFrame unggahan. Kembalikan (df_bersih, galat[], peringatan[]).
    Nama kolom dinormalkan (huruf kecil, spasi dipangkas). Galat: kolom wajib hilang, kolom angka bukan angka, nilai di luar 0-100, data kosong.
    Peringatan: baris kosong dibuang, duplikat, nama provinsi tidak dikenal."""
    galat, peringatan = [], []
    if d is None or len(d) == 0:
        return None, ["berkas tidak berisi baris data"], []
    d = d.copy()
    d.columns = [str(c).strip().lower() for c in d.columns]
    hilang = [c for c in WAJIB_UNGGAH if c not in d.columns]
    if hilang:
        galat.append("kolom wajib hilang: " + ", ".join(hilang) + ". Kolom yang ditemukan: " + ", ".join(d.columns))
        return None, galat, peringatan
    num = pd.to_numeric(d["tpt_persen"], errors="coerce")
    rusak = int((num.isna() & d["tpt_persen"].notna()).sum())
    if rusak:
        galat.append(f"kolom 'tpt_persen' berisi {rusak} nilai bukan angka")
    luar = int(((num < 0) | (num > 100)).sum())
    if luar:
        galat.append(f"kolom 'tpt_persen' punya {luar} nilai di luar rentang 0–100")
    if galat:
        return None, galat, peringatan
    d["tpt_persen"] = num
    if num.notna().any() and num.max() <= 1:
        peringatan.append("semua nilai 'tpt_persen' ≤ 1; kemungkinan satuan pecahan (0,059 berarti 5,9%) — periksa, nilai harus dalam persen")
    kosong = int(d["provinsi"].isna().sum() + d["tpt_persen"].isna().sum())
    d = d.dropna(subset=["provinsi", "tpt_persen"])
    if kosong:
        peringatan.append(f"{kosong} nilai kosong pada kolom wajib; barisnya diabaikan")
    if len(d) == 0:
        return None, ["tidak ada baris yang lengkap setelah baris kosong dibuang"], peringatan
    d["provinsi"] = d["provinsi"].astype(str).str.strip()
    kunci = ["provinsi"] + [c for c in ("periode", "tahun") if c in d.columns][:1]
    dup = int(d.duplicated(kunci).sum())
    if dup:
        peringatan.append(f"{dup} baris duplikat menurut {', '.join(kunci)}; analisis memakai rata-rata per provinsi")
    if provinsi_dikenal:
        dikenal = {p.lower() for p in provinsi_dikenal}
        asing = sorted({p for p in d["provinsi"] if p.lower() not in dikenal})
        if asing:
            peringatan.append(f"{len(asing)} nama provinsi tidak dikenal: " + ", ".join(asing[:5]) + (" ..." if len(asing) > 5 else ""))
    return d, galat, peringatan
