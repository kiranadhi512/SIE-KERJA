"""Membuat tabel dan memuat semua CSV di folder data/ ke database (MySQL atau SQLite).
MySQL :  python db/load_data.py          (setelah mengatur SIE_SUMBER=mysql dan SIE_DB_*)
SQLite:  SIE_SUMBER=sqlite python db/load_data.py
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent))
import koneksi  # noqa: E402

DATA = Path(__file__).parent.parent / "data"
MODE = koneksi.sumber()
PH = koneksi.placeholder()
if MODE not in ("mysql", "sqlite"):
    sys.exit("Atur SIE_SUMBER=mysql (atau sqlite) sebelum menjalankan pemuat.")


def bersih(v):
    """NaN -> None agar tersimpan sebagai NULL; numpy -> tipe Python."""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return None
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return None if np.isnan(v) else float(v)
    return v


def jalankan_skema(cur):
    sql = (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8")
    sql = re.sub(r"--.*", "", sql)
    for st in [s.strip() for s in sql.split(";") if s.strip()]:
        if MODE == "sqlite":
            if st.upper().startswith(("CREATE DATABASE", "USE ")):
                continue
            st = re.sub(r"\)\s*ENGINE=.*$", ")", st, flags=re.S)
            st = st.replace("INT AUTO_INCREMENT PRIMARY KEY", "INTEGER PRIMARY KEY AUTOINCREMENT")
            st = re.sub(r",\s*INDEX [^\n]*", "", st)
            st = st.replace("DATETIME DEFAULT CURRENT_TIMESTAMP", "TEXT DEFAULT CURRENT_TIMESTAMP")
        cur.execute(st)


def masuk(cur, tabel, kolom, baris):
    sql = f"INSERT INTO {tabel} ({','.join(kolom)}) VALUES ({','.join([PH] * len(kolom))})"
    data = [tuple(bersih(v) for v in r) for r in baris]
    if data:
        cur.executemany(sql, data)


def main():
    con = koneksi.connect(with_db=False) if MODE == "mysql" else koneksi.connect()
    cur = con.cursor()
    if MODE == "sqlite":
        cur.execute("PRAGMA foreign_keys = OFF")
    jalankan_skema(cur)

    ds = {  # id: (nama, sumber, file)
        1: ("TPT nasional", "BPS Sakernas", "nasional_clean.csv"),
        2: ("TPT provinsi semesteran", "BPS Sakernas", "tpt_provinsi_semesteran_clean.csv"),
        3: ("Pertumbuhan PDRB provinsi", "BPS", "pdrb_provinsi_clean.csv"),
        4: ("UMP provinsi", "Kemnaker / SK Gubernur (disusun kelompok)", "ump_provinsi_clean.csv"),
        5: ("Pengangguran menurut umur", "BPS Sakernas", "pengangguran_umur_clean.csv"),
        6: ("TPT menurut pendidikan", "BPS Sakernas", "tpt_pendidikan_clean.csv"),
        7: ("Lowongan dan pencari kerja Karirhub 2025", "Kemnaker (Satu Data) via Goodstats (2026)", "karirhub_2025.csv"),
        8: ("Matriks kompetitor", "Sumber publik (lihat lampiran Minggu 7)", "kompetitor.csv"),
        9: ("Hasil regresi Minggu 6", "Olahan kelompok", "hasil_regresi_minggu6.csv"),
    }
    masuk(cur, "dataset", ["id_dataset", "nama_dataset", "sumber"], [(i, a, b) for i, (a, b, _) in ds.items()])

    tpt = pd.read_csv(DATA / "tpt_provinsi_semesteran_clean.csv")
    nas = pd.read_csv(DATA / "nasional_clean.csv")
    pdrb = pd.read_csv(DATA / "pdrb_provinsi_clean.csv")
    ump = pd.read_csv(DATA / "ump_provinsi_clean.csv")
    umur = pd.read_csv(DATA / "pengangguran_umur_clean.csv")
    pend = pd.read_csv(DATA / "tpt_pendidikan_clean.csv")
    provs = sorted(set(tpt.provinsi) | set(pdrb.provinsi) | set(ump.provinsi))
    wid = {"indonesia": 1}
    wid.update({p: i + 2 for i, p in enumerate(provs)})
    masuk(cur, "wilayah", ["id_wilayah", "nama_provinsi"], [(i, p) for p, i in wid.items()])

    kol = ["id_dataset", "id_wilayah", "nama_indikator", "kelompok", "nilai", "satuan", "periode"]
    rows = []
    for r in nas.itertuples():  # nasional
        per = r.periode if isinstance(r.periode, str) else f"{int(r.tahun)}-01-01"
        rows.append((1, wid["indonesia"], r.indikator, None, r.nilai, "persen", per))
    for r in tpt.itertuples():
        rows.append((2, wid[r.provinsi], "tpt_persen", None, r.tpt_persen, "persen", r.periode))
    for r in pdrb.itertuples():
        rows.append((3, wid[r.provinsi], "pdrb_growth_persen", None, r.pdrb_growth_persen, "persen", f"{int(r.tahun)}-01-01"))
    for r in ump.itertuples():
        rows.append((4, wid[r.provinsi], "ump_rp", None, r.ump_rp, "rupiah", f"{int(r.tahun)}-01-01"))
    for r in umur.itertuples():
        for ind in ("pernah_bekerja", "tidak_pernah_bekerja", "jumlah_pengangguran"):
            rows.append((5, wid["indonesia"], "umur_" + ind, r.golongan_umur, getattr(r, ind), "orang", r.periode))
    for r in pend.itertuples():
        rows.append((6, wid["indonesia"], "tpt_pendidikan", r.tingkat_pendidikan, r.tpt_persen, "persen", f"{int(r.tahun)}-01-01"))
    masuk(cur, "economic_indicator", kol, rows)

    komp = pd.read_csv(DATA / "kompetitor.csv").fillna("n/a")
    masuk(cur, "competitor", ["id_kompetitor", "nama_platform", "jenis_layanan", "skema_harga", "proksi_kunjungan", "jangkauan"],
          [(i + 1, r.pemain, r.produk_fitur, r.harga_kisaran, r.proksi_pangsa_pasar, r.jangkauan) for i, r in enumerate(komp.itertuples())])
    kar = pd.read_csv(DATA / "karirhub_2025.csv")
    masuk(cur, "market_data", ["id_dataset", "id_kompetitor", "periode", "jumlah_lowongan", "jumlah_pencari"],
          [(7, 1, r.periode, r.lowongan, r.pencari_kerja) for r in kar.itertuples()])
    reg = pd.read_csv(DATA / "hasil_regresi_minggu6.csv")
    masuk(cur, "analysis_result", ["id_dataset", "jenis_analisis", "spesifikasi", "koefisien", "galat_baku", "p_value", "jumlah_observasi", "jumlah_provinsi"],
          [(9, r.model, r.variabel, r.koef, r.se, r.p, r.n, r.provinsi) for r in reg.itertuples()])
    # log kualitas data: jumlah nilai kosong per dataset
    for i, (a, b, f) in ds.items():
        d = pd.read_csv(DATA / f)
        kosong = int(d.isna().sum().sum())
        masuk(cur, "log_validasi", ["id_dataset", "status", "jumlah_nilai_kosong", "catatan"],
              [(i, "dimuat", kosong, f"{len(d)} baris dari {f}")])
    # catatan intelijen dihitung dari data CSV lalu disimpan
    import os
    os.environ["SIE_SUMBER"] = "csv"
    import sie_data as sd
    rek = {x["dasar"][0]: x for x in sd.rekomendasi()}
    notes = []
    for c in sd.catatan_intelijen():
        r = rek.get(c["id"])
        notes.append((1 if c["id"] == 4 else None, c["topik"], c["insight"], r["teks"] if r else None,
                      c["keyakinan"], c["batas"], r["prioritas"] if r else None))
    masuk(cur, "intelligence_note", ["id_analisis", "topik", "insight", "rekomendasi", "tingkat_keyakinan", "keterbatasan", "prioritas"], notes)
    con.commit()
    for t in ("dataset", "wilayah", "economic_indicator", "market_data", "competitor", "log_validasi", "analysis_result", "intelligence_note"):
        cur.execute(f"SELECT COUNT(*) FROM {t}")
        print(f"{t:20s} {cur.fetchone()[0]} baris")
    con.close()


if __name__ == "__main__":
    main()
