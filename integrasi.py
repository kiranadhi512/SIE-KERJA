"""Integrasi data SIE-KERJA (Minggu 11).
Sumber: TPT semesteran (BPS), PDRB growth tahunan (BPS), UMP tahunan (Kemnaker/berita).
Unit observasi hasil: provinsi-tahun. Kunci: (provinsi, tahun). Jalankan: python integrasi.py
"""
from pathlib import Path
import json
import pandas as pd

D = Path(__file__).parent / "data"
LAPORAN = {}


def profil(nama, df, kunci):
    return {"baris": len(df), "kolom": df.shape[1], "missing": int(df.isna().sum().sum()),
            "duplikasi_kunci": int(df.duplicated(kunci).sum()),
            "provinsi": df["provinsi"].nunique(), "tahun": f"{df['tahun'].min()}-{df['tahun'].max()}"}


def main():
    tpt = pd.read_csv(D / "tpt_provinsi_semesteran_clean.csv")
    pdrb = pd.read_csv(D / "pdrb_provinsi_clean.csv")
    ump = pd.read_csv(D / "ump_provinsi_clean.csv")
    LAPORAN["tpt"] = profil("tpt", tpt, ["provinsi", "tahun", "semester"])
    LAPORAN["pdrb"] = profil("pdrb", pdrb, ["provinsi", "tahun"])
    LAPORAN["ump"] = profil("ump", ump, ["provinsi", "tahun"])

    # 0) jendela analisis: tahun penuh 2021-2025 (2026 baru semester Februari, tanpa PDRB, UMP 2026 belum terverifikasi)
    LAPORAN["dikeluarkan_2026"] = {"tpt": int((tpt.tahun > 2025).sum()), "ump": int((ump.tahun > 2025).sum())}
    tpt, ump = tpt[tpt.tahun <= 2025].copy(), ump[ump.tahun <= 2025].copy()

    # 1) frekuensi: semesteran -> tahunan (unit provinsi-tahun)
    w = tpt.pivot_table(index=["provinsi", "tahun"], columns="semester", values="tpt_persen", aggfunc="first").reset_index()
    w = w.rename(columns={"februari": "tpt_feb", "agustus": "tpt_agu"})
    w["tpt_rata2"] = w[["tpt_feb", "tpt_agu"]].mean(axis=1)
    w["tpt_agu_minus_feb"] = w["tpt_agu"] - w["tpt_feb"]
    LAPORAN["tpt_tahunan"] = profil("tpt_tahunan", w, ["provinsi", "tahun"])

    # 2) merge: TPT (kiri) + PDRB, lalu + UMP, left join agar semua provinsi-tahun TPT tetap ada
    m1 = w.merge(pdrb, on=["provinsi", "tahun"], how="left", indicator="_m_pdrb")
    m2 = m1.merge(ump, on=["provinsi", "tahun"], how="left", indicator="_m_ump")
    LAPORAN["tanpa_pasangan"] = {
        "tpt_tanpa_pdrb": int((m2["_m_pdrb"] == "left_only").sum()),
        "tpt_tanpa_ump": int((m2["_m_ump"] == "left_only").sum()),
        "pdrb_tanpa_tpt": int((~pdrb.set_index(["provinsi", "tahun"]).index.isin(w.set_index(["provinsi", "tahun"]).index)).sum()),
        "ump_tanpa_tpt": int((~ump.set_index(["provinsi", "tahun"]).index.isin(w.set_index(["provinsi", "tahun"]).index)).sum()),
    }
    m2 = m2.drop(columns=["_m_pdrb", "_m_ump"]).sort_values(["provinsi", "tahun"]).reset_index(drop=True)
    prev = m2.groupby("provinsi")["ump_rp"].shift(1)
    m2["ump_yoy_persen"] = (m2["ump_rp"] / prev - 1) * 100
    LAPORAN["hasil"] = profil("hasil", m2, ["provinsi", "tahun"])
    # pemeriksaan sampel manual: nilai hasil harus sama dengan nilai di tabel sumber
    sampel = [("aceh", 2022), ("dki jakarta", 2024), ("papua pegunungan", 2025), ("bali", 2023), ("jawa barat", 2025)]
    cek = []
    for p, t in sampel:
        r = m2[(m2.provinsi == p) & (m2.tahun == t)].iloc[0]
        f = tpt[(tpt.provinsi == p) & (tpt.tahun == t)].set_index("semester")["tpt_persen"]
        g = pdrb[(pdrb.provinsi == p) & (pdrb.tahun == t)]["pdrb_growth_persen"]
        u = ump[(ump.provinsi == p) & (ump.tahun == t)]["ump_rp"]
        ok = (abs(r.tpt_feb - f["februari"]) < 1e-9 and abs(r.tpt_agu - f["agustus"]) < 1e-9
              and (pd.isna(r.pdrb_growth_persen) if g.empty or pd.isna(g.iloc[0]) else abs(r.pdrb_growth_persen - g.iloc[0]) < 1e-9)
              and (pd.isna(r.ump_rp) if u.empty or pd.isna(u.iloc[0]) else abs(r.ump_rp - u.iloc[0]) < 1e-6))
        cek.append({"provinsi": p, "tahun": t, "tpt_feb": float(r.tpt_feb), "tpt_agu": float(r.tpt_agu),
                    "pdrb": None if pd.isna(r.pdrb_growth_persen) else float(r.pdrb_growth_persen),
                    "ump": None if pd.isna(r.ump_rp) else float(r.ump_rp), "cocok": bool(ok)})
    LAPORAN["sampel"] = cek
    LAPORAN["hasil"]["missing_per_kolom"] = {k: int(v) for k, v in m2.isna().sum().items() if v}
    return m2


if __name__ == "__main__":
    h = main()
    h.to_csv(D / "dataset_terintegrasi_provinsi_tahun.csv", index=False)
    (D / "laporan_integrasi.json").write_text(json.dumps(LAPORAN, indent=2, ensure_ascii=False))
    print(json.dumps(LAPORAN, indent=2, ensure_ascii=False))
