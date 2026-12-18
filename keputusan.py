"""Decision support SIE-KERJA (Minggu 12): Weighted Sum Model (WSM) dengan normalisasi rasio.

Keputusan yang didukung: provinsi mana yang diprioritaskan untuk program pilot pelatihan
vokasi dan penempatan kerja, berdasarkan data terintegrasi (dataset_terintegrasi_provinsi_tahun.csv).
Fungsi di sini murni pandas/numpy (tanpa Streamlit) agar mudah diuji.

Rumus (Σw = 1):
  benefit : r_ij = x_ij / max(x_j)
  cost    : r_ij = min(x_j) / x_ij      (x_ij harus > 0)
  skor    : V_i  = Σ_j w_j * r_ij
Skor adalah alat bantu urut prioritas, bukan keputusan otomatis.
"""
import numpy as np
import pandas as pd

# kode: (nama, arah, bobot dasar, definisi singkat)
KRITERIA = {
    "C1": dict(nama="TPT rata-rata tahun analisis", arah="benefit", bobot=0.35, satuan="%",
               ket="Rata-rata TPT Februari dan Agustus; makin tinggi, kebutuhan makin besar."),
    "C2": dict(nama="Kenaikan TPT dibanding tahun sebelumnya", arah="benefit", bobot=0.20, satuan="poin persentase",
               ket="Selisih TPT rata-rata tahun ini dan tahun lalu; penurunan dihitung 0 (tidak diberi nilai tambah)."),
    "C3": dict(nama="Pertumbuhan PDRB tahun analisis", arah="cost", bobot=0.20, satuan="%",
               ket="Makin rendah pertumbuhan, makin kecil daya serap kerja, sehingga prioritas makin tinggi."),
    "C4": dict(nama="TPT rata-rata 2021 sampai tahun analisis", arah="benefit", bobot=0.25, satuan="%",
               ket="Rata-rata TPT tahunan; mengukur masalah yang menetap, bukan hanya satu tahun."),
}
KODE = list(KRITERIA)

SKENARIO = {
    "Dasar": {"C1": 0.35, "C2": 0.20, "C3": 0.20, "C4": 0.25},
    "Skenario 1: TPT tahun ini lebih ditekankan": {"C1": 0.50, "C2": 0.15, "C3": 0.15, "C4": 0.20},
    "Skenario 2: tren kenaikan lebih ditekankan": {"C1": 0.25, "C2": 0.40, "C3": 0.15, "C4": 0.20},
    "Skenario 3: bobot sama": {"C1": 0.25, "C2": 0.25, "C3": 0.25, "C4": 0.25},
    "Skenario 4: masalah menetap lebih ditekankan": {"C1": 0.20, "C2": 0.10, "C3": 0.20, "C4": 0.50},
}


def kandidat(panel, tahun, n=5):
    """Shortlist: n provinsi dengan TPT rata-rata tertinggi pada tahun analisis (tanpa nilai kosong)."""
    d = panel[(panel.tahun == tahun) & panel.tpt_rata2.notna() & panel.pdrb_growth_persen.notna()]
    return d.nlargest(n, "tpt_rata2")["provinsi"].tolist()


def matriks(panel, provinsi, tahun):
    """Matriks keputusan awal X (alternatif x kriteria) dari data terintegrasi."""
    rows = []
    for p in provinsi:
        s = panel[panel.provinsi == p].sort_values("tahun")
        a = s[s.tahun == tahun]
        if a.empty:   # provinsi baru / tahun tanpa data: baris kosong, ditolak oleh periksa()
            rows.append(dict(provinsi=p, C1=np.nan, C2=np.nan, C3=np.nan, C4=np.nan, selisih_tpt_mentah=np.nan, lonjakan_maks=np.nan, n_tahun=0))
            continue
        a = a.iloc[0]
        lalu = s[s.tahun == tahun - 1]
        yoy = a.tpt_rata2 - lalu.iloc[0].tpt_rata2 if not lalu.empty else np.nan
        rata = s[s.tahun <= tahun].tpt_rata2.mean()
        lonjak = s[s.tahun <= tahun].tpt_rata2.diff().abs().max()
        rows.append(dict(provinsi=p, C1=a.tpt_rata2, C2=max(yoy, 0.0) if pd.notna(yoy) else np.nan,
                         C3=a.pdrb_growth_persen, C4=rata, selisih_tpt_mentah=yoy, lonjakan_maks=lonjak, n_tahun=int(s[s.tahun <= tahun].tpt_rata2.notna().sum())))
    return pd.DataFrame(rows).set_index("provinsi")


def periksa(X, bobot, nama=None):
    """Daftar masalah input; kosong berarti aman dihitung. nama: fungsi untuk menampilkan nama provinsi."""
    nama = nama or (lambda p: p)
    m = []
    if X.shape[0] < 2:
        m.append("Pilih minimal dua alternatif.")
    nilai = X[KODE]
    for p in nilai.index[nilai.isna().any(axis=1)]:
        m.append(f"{nama(p)}: ada kriteria tanpa data, alternatif tidak dapat dinilai.")
    for k in KODE:
        if KRITERIA[k]["arah"] == "cost" and (nilai[k].dropna() <= 0).any():
            sebab = ", ".join(nama(p) for p in nilai.index[nilai[k].notna() & (nilai[k] <= 0)])
            m.append(f"{k} bersifat cost dan memerlukan nilai positif; ada nilai nol atau negatif pada {sebab}.")
        if k != "C2" and KRITERIA[k]["arah"] == "benefit" and nilai[k].dropna().max() <= 0:
            m.append(f"{k}: seluruh alternatif bernilai nol atau negatif; tidak dapat dinormalisasi.")
    if any(bobot[k] < 0 for k in KODE) or sum(bobot[k] for k in KODE) <= 0:
        m.append("Bobot harus tidak negatif dan jumlahnya lebih dari nol.")
    return m


def normalkan_bobot(bobot):
    s = sum(bobot[k] for k in KODE)
    return {k: bobot[k] / s for k in KODE}


def normalisasi(X):
    R = pd.DataFrame(index=X.index)
    for k in KODE:
        if KRITERIA[k]["arah"] == "benefit":
            mx = X[k].max()
            R[k] = X[k] / mx if mx > 0 else 0.0   # C2: bila semua alternatif tidak naik, semuanya 0 (tidak membedakan)
        else:
            R[k] = X[k].min() / X[k]
    return R


def hitung(X, bobot):
    """Mengembalikan DataFrame: R (normalisasi), skor, peringkat. Bobot dinormalkan agar Σw = 1."""
    w = normalkan_bobot(bobot)
    R = normalisasi(X[KODE])
    out = R.copy()
    out["skor"] = sum(w[k] * R[k] for k in KODE)
    out["peringkat"] = out["skor"].rank(ascending=False, method="min").astype(int)
    return out.sort_values("skor", ascending=False)


def kontribusi(X, bobot):
    """w_j * r_ij per kriteria (untuk melihat kriteria yang menentukan skor)."""
    w = normalkan_bobot(bobot)
    R = normalisasi(X[KODE])
    return pd.DataFrame({k: w[k] * R[k] for k in KODE})


def tabel_skenario(X, skenario=SKENARIO):
    """Peringkat tiap alternatif pada setiap skenario bobot."""
    hasil = {}
    for nama, b in skenario.items():
        hasil[nama] = hitung(X, b)["peringkat"]
    return pd.DataFrame(hasil)


def ketahanan(X, bobot, n=5000, seed=12):
    """Uji ketahanan: bobot acak (Dirichlet berpusat pada bobot dasar). Mengembalikan proporsi
    simulasi tempat setiap alternatif berperingkat 1. Konsentrasi 20 -> bobot bervariasi sekitar +/- 0,1."""
    rng = np.random.default_rng(seed)
    w0 = np.array([normalkan_bobot(bobot)[k] for k in KODE])
    W = rng.dirichlet(w0 * 20, size=n)
    R = normalisasi(X[KODE]).values
    skor = W @ R.T
    pertama = skor.argmax(axis=1)
    return pd.Series(np.bincount(pertama, minlength=len(X)) / n, index=X.index)
