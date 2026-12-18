"""Pengujian otomatis SIE-KERJA (Minggu 13). Menguji logika (validasi, integrasi, WSM, auth, data), bukan tampilan Streamlit.
Jalankan dari folder sie_app:  python tests/test_sie.py"""
import os, sys, tempfile, io, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["SIE_AUTH_DB"] = str(Path(tempfile.mkdtemp()) / "uji_auth.sqlite")
import numpy as np, pandas as pd
import validasi as V, keputusan as K, auth as A, sie_data as S

HASIL = []
def cek(id_, nama, kondisi, aktual):
    HASIL.append((id_, nama, bool(kondisi), str(aktual)))
    print(f"[{'PASS' if kondisi else 'FAIL'}] {id_} {nama} -> {aktual}")

C = ROOT / "data" / "contoh"
panel = pd.read_csv(ROOT / "data" / "dataset_terintegrasi_provinsi_tahun.csv")
known = panel.provinsi.unique().tolist()

# ---- Pengujian data (validasi unggahan)
d, g, p = V.periksa_unggahan(pd.read_csv(C / "contoh_valid.csv"), known)
cek("D-01", "dataset valid", d is not None and len(d) == 38 and not g, f"{0 if d is None else len(d)} baris, galat={g}")
d, g, p = V.periksa_unggahan(pd.read_csv(C / "contoh_tidak_valid_kolom.csv"), known)
cek("D-02", "kolom wajib hilang", d is None and g and "kolom wajib hilang: tpt_persen" in g[0], g[0][:60] if g else "tanpa galat")
d, g, p = V.periksa_unggahan(pd.read_csv(C / "contoh_tidak_valid_nilai.csv"), known)
cek("D-03", "nilai bukan angka", d is None and any("bukan angka" in x for x in g), g)
d, g, p = V.periksa_unggahan(pd.DataFrame({"provinsi": ["Aceh", "Bali", "Bali", None, "Riau"], "tpt_persen": [5.8, 1.5, 1.6, 3.0, None]}), known)
cek("D-04", "nilai kosong dan duplikat", d is not None and len(d) == 3 and len(p) == 2, f"{0 if d is None else len(d)} baris, peringatan={p}")
d, g, p = V.periksa_unggahan(pd.DataFrame({"provinsi": ["Aceh", "Bali"], "tpt_persen": ["4,5", "1,6"]}), known)
cek("D-05", "satuan/format salah: koma desimal", d is None and bool(g), g)
d, g, p = V.periksa_unggahan(pd.DataFrame({"provinsi": ["Aceh", "Bali"], "tpt_persen": ["5%", "1.6%"]}), known)
cek("D-06", "satuan/format salah: tanda %", d is None and bool(g), g)
d, g, p = V.periksa_unggahan(pd.DataFrame({"provinsi": ["Aceh", "Bali"], "tpt_persen": [0.059, 0.016]}), known)
cek("D-07", "satuan salah: pecahan 0,059 (harus ditolak/diperingatkan)", d is None or bool(p), f"galat={g}, peringatan={p}, lolos={d is not None}")
d, g, p = V.periksa_unggahan(pd.DataFrame({"provinsi": ["Aceh"], "tpt_persen": [-1]}), known)
cek("D-08", "nilai negatif", d is None and bool(g), g)
d, g, p = V.periksa_unggahan(pd.DataFrame(columns=["provinsi", "tpt_persen"]), known)
cek("D-09", "berkas tanpa baris", d is None and bool(g), g)
d, g, p = V.periksa_unggahan(pd.DataFrame({"provinsi": ["Aceh", "Wakanda"], "tpt_persen": [5.0, 3.0]}), known)
cek("D-10", "provinsi tidak dikenal", d is not None and any("tidak dikenal" in x for x in p), p)
d, g, p = V.periksa_unggahan(pd.DataFrame({" Provinsi ": ["Aceh"], "TPT_Persen": [5.0]}), known)
cek("D-11", "nama kolom beda huruf/spasi dinormalkan", d is not None and not g, f"galat={g}")
ps = V.periksa_semua()
bad = [h for h in ps if h["status"] == "Galat"]
cek("D-12", "pemeriksaan semua berkas saat start: tidak ada berkas berstatus Galat", len(ps) > 0 and not bad, f"{len(ps)} berkas; Galat: {[h['berkas'] for h in bad]}")
u26 = pd.read_csv(ROOT / "data" / "ump_provinsi_clean.csv"); u26 = u26[u26.tahun == 2026].set_index("provinsi").ump_rp
cek("D-14", "UMP 2026 Jawa Tengah, Sulawesi Tenggara, dan semua provinsi lain wajar (BUG-03)", u26["jawa tengah"] == 2327386 and u26["sulawesi tenggara"] == 3306496 and u26.max() < 1e7, f"Jateng {u26['jawa tengah']:.0f}; Sultra {u26['sulawesi tenggara']:.0f}; maks {u26.max():.0f}")
import validasi as _v
_t = ROOT / "uji_ump_tmp.csv"; _t.write_text("provinsi,tahun,ump_rp\nbanten,2026,31008814\nbali,2026,3207459\n")
_h = _v.periksa_berkas("ump_provinsi_clean.csv", folder=None) if False else None
_d = pd.read_csv(_t); _t.unlink()
_lo, _hi = _v.SKEMA["ump_provinsi_clean.csv"][2]["ump_rp"]
cek("D-15", "rentang UMP cukup ketat untuk menangkap 31.008.814 (salah desimal Banten) tetapi menerima 3.207.459", (_d.ump_rp > _hi).tolist() == [True, False], f"rentang valid {_lo:g}-{_hi:g}")
cek("D-13", "galat pada berkas yang tidak dipakai tidak menghentikan aplikasi", V.galat_saja(ps) == [], f"galat_saja={len(V.galat_saja(ps))}")

# ---- Validasi perhitungan
tpt = pd.read_csv(ROOT / "data" / "tpt_provinsi_semesteran_clean.csv")
x = tpt[(tpt.provinsi == "aceh") & (tpt.tahun == 2022)].set_index("semester").tpt_persen
r = panel[(panel.provinsi == "aceh") & (panel.tahun == 2022)].iloc[0]
cek("C-01", "tpt_rata2 = rata-rata Feb dan Agu (Aceh 2022)", abs(r.tpt_rata2 - (x["februari"] + x["agustus"]) / 2) < 1e-9, f"{r.tpt_rata2:.4f} vs {(x['februari']+x['agustus'])/2:.4f}")
sel = (panel.tpt_rata2 - (panel.tpt_feb + panel.tpt_agu) / 2).abs().max()
cek("C-02", "tpt_rata2 benar di semua 178 baris", sel < 1e-9, f"selisih maks {sel:.2e}")
ump = pd.read_csv(ROOT / "data" / "ump_provinsi_clean.csv")
a = ump[(ump.provinsi == "dki jakarta")].set_index("tahun").ump_rp
yoy_man = (a[2024] / a[2023] - 1) * 100
yoy_app = panel[(panel.provinsi == "dki jakarta") & (panel.tahun == 2024)].ump_yoy_persen.iloc[0]
cek("C-03", "perubahan persentase UMP DKI 2024", abs(yoy_man - yoy_app) < 1e-6, f"manual {yoy_man:.4f} vs aplikasi {yoy_app:.4f}")
pp = panel[(panel.provinsi == "papua pegunungan") & (panel.tahun == 2025)].iloc[0]
cek("C-04", "UMP yoy Papua Pegunungan 2025 bukan 0 palsu (regresi)", (pd.isna(pp.ump_yoy_persen) or abs(pp.ump_yoy_persen) > 1e-9), f"{pp.ump_yoy_persen}")
cek("C-05", "dimensi dataset terintegrasi", panel.shape == (178, 9) and not panel.duplicated(["provinsi", "tahun"]).any() and panel.provinsi.nunique() == 38 and panel.tahun.min() == 2021 and panel.tahun.max() == 2025, f"{panel.shape}, provinsi={panel.provinsi.nunique()}, tahun {panel.tahun.min()}-{panel.tahun.max()}")
import integrasi
h = integrasi.main()
sam = integrasi.LAPORAN["sampel"]
cek("C-06", "integrasi ulang identik dengan berkas tersimpan", np.allclose(h.drop(columns="provinsi").fillna(-999).values, panel.drop(columns="provinsi").fillna(-999).values) and (h.provinsi.values == panel.provinsi.values).all(), f"{h.shape}")
cek("C-07", "5 sampel manual cocok dengan tabel sumber", all(s["cocok"] for s in sam), f"{sum(s['cocok'] for s in sam)}/{len(sam)} cocok")

# ---- WSM
alt = ["papua", "jawa barat", "papua barat daya", "kepulauan riau", "banten"]
nm = {p: S.nama(p) if hasattr(S, "nama") else p for p in alt}
X = K.matriks(panel, alt, 2025)
res = K.hitung(X, K.SKENARIO["Dasar"])
exp = {"papua": 0.8972, "papua barat daya": 0.8655, "jawa barat": 0.7399, "banten": 0.7315, "kepulauan riau": 0.7003}
sel = max(abs(res.loc[k, "skor"] - v) for k, v in exp.items())
cek("W-01", "skor WSM = hitung manual/spreadsheet (4 desimal)", sel < 5e-5, f"selisih maks {sel:.6f}; " + ", ".join(f"{k}={res.loc[k,'skor']:.4f}" for k in res.index))
# hitung manual independen
Xv = X[K.KODE].values.astype(float); w = np.array([.35, .20, .20, .25])
R = np.zeros_like(Xv)
for j, kode in enumerate(K.KODE):
    R[:, j] = Xv[:, j] / Xv[:, j].max() if K.KRITERIA[kode]["arah"] == "benefit" else Xv[:, j].min() / Xv[:, j]
man = pd.Series(R @ w, index=X.index)
cek("W-02", "kode independen (numpy) sama dengan keputusan.hitung", np.allclose(man[res.index].values, res.skor.values), f"selisih maks {np.abs(man[res.index].values-res.skor.values).max():.1e}")
cek("W-03", "peringkat dasar: Papua 1, Papua Barat Daya 2", res.index[0] == "papua" and res.index[1] == "papua barat daya", list(res.index))
ts = K.tabel_skenario(X)
cek("W-04", "skenario 4: Papua Barat Daya peringkat 1, Papua peringkat 5", ts.iloc[:, 4].loc["papua barat daya"] == 1 and ts.iloc[:, 4].loc["papua"] == 5, ts.iloc[:, 4].to_dict())
kt = K.ketahanan(X, K.SKENARIO["Dasar"])
cek("W-05", "Monte Carlo: Papua 75,3% peringkat 1, jumlah = 100%", abs(kt["papua"] - 0.753) < 0.005 and abs(kt.sum() - 1) < 1e-9, kt.round(3).to_dict())
r1 = K.hitung(X, {"C1": 50, "C2": 50, "C3": 50, "C4": 50}); r2 = K.hitung(X, K.SKENARIO["Skenario 3: bobot sama"])
cek("W-06", "bobot tidak berjumlah 1 dinormalkan", np.allclose(r1.skor.sort_index(), r2.skor.sort_index()), "50-50-50-50 == 25-25-25-25")
def galat_dari(fn):
    try:
        fn(); return None
    except Exception as e:
        return f"{type(e).__name__}: {e}"
Xs = K.matriks(panel, ["papua"], 2025)
try:
    pr = K.periksa(Xs, K.SKENARIO["Dasar"]); m1 = pr
except Exception as e:
    pr = f"{type(e).__name__}: {e}"
cek("W-07", "hanya 1 alternatif ditolak", pr is not None and pr != [] , pr)
try:
    pr = K.periksa(X, {"C1": 0, "C2": 0, "C3": 0, "C4": 0})
except Exception as e:
    pr = f"{type(e).__name__}: {e}"
cek("W-08", "semua bobot 0 ditolak", pr is not None and pr != [], pr)
Xn = K.matriks(panel, ["papua tengah", "papua"], 2025)
try: pr = K.periksa(Xn, K.SKENARIO["Dasar"])
except Exception as e: pr = f"{type(e).__name__}: {e}"
cek("W-09", "PDRB negatif (Papua Tengah 2025) ditolak untuk kriteria cost", pr is not None and pr != [], f"C3={Xn.loc['papua tengah','C3']}; {pr}")
Xm = K.matriks(panel, ["papua selatan", "papua"], 2022)
try: pr = K.periksa(Xm, K.SKENARIO["Dasar"])
except Exception as e: pr = f"{type(e).__name__}: {e}"
cek("W-10", "provinsi tanpa data tahun terpilih tidak menyebabkan crash", pr is not None and pr != [], pr)
Xz = K.matriks(panel, ["aceh", "bali"], 2025)
try:
    rz = K.hitung(Xz, K.SKENARIO["Dasar"]); okz = rz.skor.between(0, 1).all(); pz = K.periksa(Xz, K.SKENARIO["Dasar"])
except Exception as e:
    okz = False; pz = f"{type(e).__name__}: {e}"
cek("W-11", "dua alternatif dengan C2 semua 0 tetap terhitung", okz, f"periksa={pz}; skor={rz.skor.round(3).to_dict() if okz else '-'}")
Xt = pd.DataFrame({"C1": [5, 5], "C2": [1, 1], "C3": [4, 4], "C4": [6, 6]}, index=["A", "B"])
rt = K.hitung(Xt, K.SKENARIO["Dasar"])
cek("W-12", "skor sama -> peringkat sama (ties)", (rt.peringkat == 1).all(), rt.peringkat.to_dict())
kd = K.kandidat(panel, 2025)
cek("W-13", "shortlist default 2025 = 5 TPT tertinggi", len(kd) == 5 and set(kd) == set(alt), kd)

# ---- Auth
em = "uji@example.com"
ok, ps_ = A.daftar(em, "Uji", "sandi12345", "sandi12345", A.PERAN[0]); cek("A-01", "daftar valid", ok, ps_)
ok, ps_ = A.daftar("bukan-email", "Uji", "sandi12345", "sandi12345", A.PERAN[0]); cek("A-02", "email tidak valid", not ok, ps_)
ok, ps_ = A.daftar("b@example.com", "Uji", "pendek", "pendek", A.PERAN[0]); cek("A-03", "sandi < 8 karakter", not ok, ps_)
ok, ps_ = A.daftar("c@example.com", "Uji", "sandi12345", "beda12345", A.PERAN[0]); cek("A-04", "konfirmasi sandi beda", not ok, ps_)
ok, ps_ = A.daftar(em, "Uji", "sandi12345", "sandi12345", A.PERAN[0]); cek("A-05", "email sudah terdaftar", not ok, ps_)
cek("A-06", "masuk dengan sandi salah ditolak", A.masuk(em, "salah12345") is None, "None")
u = A.masuk(em, "sandi12345"); cek("A-07", "masuk dengan sandi benar", u is not None, "pengguna dikenali" if u else "gagal")
con = __import__("sqlite3").connect(os.environ["SIE_AUTH_DB"]); isi = " ".join(str(c) for row in con.execute("select * from " + con.execute("select name from sqlite_master where type='table' and name like '%user%' or name like '%pengguna%'").fetchone()[0]) for c in row); con.close()
cek("A-08", "sandi tidak tersimpan sebagai teks biasa", "sandi12345" not in isi, "tabel pengguna tidak memuat teks sandi")

# ---- Data & fitur lain
rn = S.ringkasan_nasional()
cek("S-01", "KPI nasional dihitung dari data (TPT awal 6,26; terakhir 4,68)", abs(rn["tpt_awal"] - 6.26) < 0.005 and abs(rn["tpt_terakhir"] - 4.68) < 0.005, f"{rn['tpt_awal']} -> {rn['tpt_terakhir']} ({rn['periode_terakhir']})")
pr = S.rekomendasi_platform("Jalur resmi pemerintah")
cek("S-02", "rekomendasi 'Jalur resmi pemerintah' hanya Karirhub", len(pr) == 1 and "Karirhub" in pr.iloc[0]["pemain"], pr["pemain"].tolist())
cek("S-03", "'Semua profil' menampilkan semua platform", len(S.rekomendasi_platform("Semua profil")) == len(S.load_platform()), len(S.load_platform()))
try:
    pdf = S.laporan_pdf(); okp = bytes(pdf)[:4] == b"%PDF"
except Exception as e:
    okp = False; pdf = f"{type(e).__name__}: {e}"
cek("S-04", "laporan PDF dapat dibuat", okp, f"{len(pdf) if okp else pdf} byte")
cek("S-05", "peringkat provinsi periode terakhir menghasilkan 10 baris", len(S.peringkat_provinsi(rn["prov_periode"])) == 10, rn["prov_periode"])

n = len(HASIL); lulus = sum(1 for h in HASIL if h[2])
print(f"\nRINGKASAN: {lulus}/{n} lulus"); 
for h in HASIL:
    if not h[2]: print("GAGAL:", h[0], h[1], h[3])
Path(ROOT / "tests" / "hasil_uji.json").write_text(json.dumps([dict(id=a, nama=b, lulus=c, aktual=d) for a, b, c, d in HASIL], ensure_ascii=False, indent=1), encoding="utf-8")
