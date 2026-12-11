"""Lapisan data SIE (tanpa Streamlit) agar mudah diuji. Semua angka berasal dari berkas CSV di folder data/."""
import sys
from pathlib import Path
import pandas as pd

DATA = Path(__file__).parent / "data"
sys.path.insert(0, str(Path(__file__).parent / "db"))
import koneksi  # noqa: E402  (mengatur sumber data: csv / mysql / sqlite)
MARET = {"februari": "Feb", "agustus": "Agu"}


def fmt(x, n=2):
    """Format angka gaya Indonesia: 4,68 / 1.234,5. NaN menjadi tanda hubung."""
    if x is None or pd.isna(x):
        return "–"
    s = f"{x:,.{n}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def nama(p):
    """Judul nama provinsi dari huruf kecil (di yogyakarta -> DI Yogyakarta)."""
    t = p.title().replace("Di ", "DI ").replace("Dki ", "DKI ")
    return t


def _db():
    return koneksi.sumber() in ("mysql", "sqlite")


def _q(sql):
    con = koneksi.connect()
    try:
        return pd.read_sql_query(sql, con)
    finally:
        con.close()


_EKON = ("SELECT w.nama_provinsi AS provinsi, e.kelompok, e.nama_indikator AS indikator, e.nilai, e.periode "
         "FROM economic_indicator e JOIN wilayah w ON w.id_wilayah = e.id_wilayah ")


def _ekon(where):
    d = _q(_EKON + "WHERE " + where)
    d["periode"] = pd.to_datetime(d["periode"])
    d["nilai"] = pd.to_numeric(d["nilai"])
    return d


def load_nasional():
    if _db():
        d = _ekon("w.nama_provinsi = 'indonesia' AND e.nama_indikator IN ('tpt_persen', 'pdrb_growth_persen')")
        d["tahun"] = d["periode"].dt.year
        tpt = d[d.indikator == "tpt_persen"][["indikator", "tahun", "periode", "nilai"]].copy()
        pdrb = d[d.indikator == "pdrb_growth_persen"].sort_values("tahun")[["tahun", "nilai"]].reset_index(drop=True)
    else:
        d = pd.read_csv(DATA / "nasional_clean.csv")
        tpt = d[d.indikator == "tpt_persen"].copy()
        tpt["periode"] = pd.to_datetime(tpt["periode"])
        pdrb = d[d.indikator == "pdrb_growth_persen"][["tahun", "nilai"]].reset_index(drop=True)
    tpt["semester"] = tpt["periode"].dt.month.map({2: "Feb", 8: "Agu"})
    return tpt.sort_values("periode"), pdrb


def load_tpt_semester():
    if _db():
        d = _ekon("w.nama_provinsi <> 'indonesia' AND e.nama_indikator = 'tpt_persen'")
        d = d.rename(columns={"nilai": "tpt_persen"})
        d["tahun"] = d["periode"].dt.year
        d["semester"] = d["periode"].dt.month.map({2: "februari", 8: "agustus"})
        d = d[["provinsi", "tahun", "semester", "tpt_persen", "periode"]]
    else:
        d = pd.read_csv(DATA / "tpt_provinsi_semesteran_clean.csv")
        d["periode"] = pd.to_datetime(d["periode"])
    d["label"] = d["semester"].map(MARET) + " " + d["periode"].dt.year.astype(str)
    d["provinsi_nama"] = d["provinsi"].map(nama)
    return d


def _panel_dari_db():
    t = _ekon("w.nama_provinsi <> 'indonesia' AND e.nama_indikator = 'tpt_persen'")
    t["tahun"] = t["periode"].dt.year
    feb = t[t.periode.dt.month == 2].rename(columns={"nilai": "tpt_feb"})[["provinsi", "tahun", "tpt_feb"]]
    agu = t[t.periode.dt.month == 8].rename(columns={"nilai": "tpt_agu"})[["provinsi", "tahun", "tpt_agu"]]
    p = _ekon("w.nama_provinsi <> 'indonesia' AND e.nama_indikator = 'pdrb_growth_persen'")
    p["tahun"] = p["periode"].dt.year
    p = p.rename(columns={"nilai": "pdrb_growth_persen"})[["provinsi", "tahun", "pdrb_growth_persen"]]
    u = _ekon("w.nama_provinsi <> 'indonesia' AND e.nama_indikator = 'ump_rp'")
    u["tahun"] = u["periode"].dt.year
    u = u.rename(columns={"nilai": "ump_rp"})[["provinsi", "tahun", "ump_rp"]]
    tahun = [y for y in sorted(t.tahun.unique()) if y <= 2025]
    kerangka = pd.MultiIndex.from_product([sorted(set(t.provinsi) | set(p.provinsi) | set(u.provinsi)), tahun],
                                          names=["provinsi", "tahun"]).to_frame(index=False)
    d = kerangka
    for x in (feb, agu, p, u):
        d = d.merge(x, on=["provinsi", "tahun"], how="left")
    d["tpt_rata2"] = d[["tpt_feb", "tpt_agu"]].mean(axis=1, skipna=False)
    d["tpt_agu_minus_feb"] = d["tpt_agu"] - d["tpt_feb"]
    return d


def load_panel():
    """Panel provinsi-tahun. Kenaikan UMP dihitung ulang dari UMP: bila UMP tahun ini atau
    tahun lalu kosong, kenaikannya kosong (memperbaiki nilai 0,0 palsu pada Papua Pegunungan 2025)."""
    d = _panel_dari_db() if _db() else pd.read_csv(DATA / "dataset_terintegrasi_provinsi_tahun.csv")
    d = d.sort_values(["provinsi", "tahun"]).reset_index(drop=True)
    prev = d.groupby("provinsi")["ump_rp"].shift(1)
    d["ump_yoy_persen"] = (d["ump_rp"] / prev - 1) * 100
    d["tpt_yoy"] = d["tpt_rata2"] - d.groupby("provinsi")["tpt_rata2"].shift(1)
    d["provinsi_nama"] = d["provinsi"].map(nama)
    return d


def load_umur():
    if _db():
        d = _ekon("e.nama_indikator LIKE 'umur%'")
        d["indikator"] = d["indikator"].str.replace("umur_", "", regex=False)
        d = d.pivot_table(index=["kelompok", "periode"], columns="indikator", values="nilai", aggfunc="first").reset_index()
        d = d.rename(columns={"kelompok": "golongan_umur"})
        d["tahun"] = d["periode"].dt.year
        d["semester"] = d["periode"].dt.month.map({2: "februari", 8: "agustus"})
    else:
        d = pd.read_csv(DATA / "pengangguran_umur_clean.csv")
        d["periode"] = pd.to_datetime(d["periode"])
    d["label"] = d["semester"].map(MARET) + " " + d["periode"].dt.year.astype(str)
    return d


def load_pendidikan():
    if _db():
        d = _ekon("e.nama_indikator = 'tpt_pendidikan'")
        return pd.DataFrame({"tingkat_pendidikan": d["kelompok"], "tpt_persen": d["nilai"], "tahun": d["periode"].dt.year})
    return pd.read_csv(DATA / "tpt_pendidikan_clean.csv")


def load_regresi():
    if _db():
        d = _q("SELECT jenis_analisis AS model, spesifikasi AS variabel, koefisien AS koef, galat_baku AS se, "
               "p_value AS p, jumlah_observasi AS n, jumlah_provinsi AS provinsi FROM analysis_result ORDER BY id")
        for k in ("koef", "se", "p"):
            d[k] = pd.to_numeric(d[k])
    else:
        d = pd.read_csv(DATA / "hasil_regresi_minggu6.csv")
    d["signifikan (p<0,05)"] = d["p"].lt(0.05).map({True: "Ya", False: "Tidak"})
    return d


def load_karirhub():
    if _db():
        d = _q("SELECT periode, jumlah_lowongan AS lowongan, jumlah_pencari AS pencari_kerja FROM market_data ORDER BY id")
    else:
        d = pd.read_csv(DATA / "karirhub_2025.csv")
    d["pencari_per_lowongan"] = d["pencari_kerja"] / d["lowongan"]
    return d


def load_platform():
    """Rekomendasi platform lowongan: url dan profil diisi kelompok (URL diverifikasi pengguna)."""
    return pd.read_csv(DATA / "platform_lowongan.csv").fillna("")


def rekomendasi_platform(profil):
    """Aturan sederhana: platform yang mencantumkan profil terpilih; urutan Karirhub dahulu bila jalur resmi."""
    p = load_platform()
    if profil == "Semua profil":
        return p
    return p[p["profil"].str.split(";").apply(lambda t: profil in t)]


def load_kompetitor():
    if _db():
        d = _q("SELECT nama_platform AS pemain, proksi_kunjungan AS proksi_pangsa_pasar, skema_harga AS harga_kisaran, "
               "jenis_layanan AS produk_fitur, jangkauan FROM competitor ORDER BY id_kompetitor")
        return d.fillna("n/a")
    return pd.read_csv(DATA / "kompetitor.csv").fillna("n/a")


def ringkasan_nasional():
    """KPI halaman ringkasan: semua dihitung dari data, bukan diketik."""
    tpt, pdrb = load_nasional()
    sem = load_tpt_semester()
    terakhir = tpt.iloc[-1]
    feb = tpt[tpt.semester == "Feb"].sort_values("periode")
    sebelum = feb.iloc[-2]
    p_akhir = sem["periode"].max()
    s = sem[(sem.periode == p_akhir) & sem.tpt_persen.notna()].sort_values("tpt_persen", ascending=False)
    return dict(
        tpt_terakhir=terakhir.nilai, periode_terakhir=terakhir.periode, tpt_sebelumnya=sebelum.nilai,
        tpt_awal=feb.iloc[0].nilai, periode_awal=feb.iloc[0].periode,
        pdrb_terakhir=pdrb.iloc[-1].nilai, pdrb_tahun=int(pdrb.iloc[-1].tahun),
        prov_tertinggi=s.iloc[0].provinsi_nama, prov_tertinggi_tpt=s.iloc[0].tpt_persen, prov_periode=p_akhir,
    )


def peringkat_provinsi(periode, n=10):
    sem = load_tpt_semester()
    d = sem[(sem.periode == periode) & sem.tpt_persen.notna()].nlargest(n, "tpt_persen")
    return d[["provinsi_nama", "tpt_persen"]].reset_index(drop=True)


def kelompok_tertinggi(mode):
    """Kelompok dengan nilai tertinggi: pendidikan (TPT, tahun terakhir) atau umur (jumlah penganggur, periode terakhir)."""
    if mode == "Pendidikan":
        p = load_pendidikan()
        t = p[p.tahun == p.tahun.max()].nlargest(1, "tpt_persen").iloc[0]
        return t.tingkat_pendidikan, f"{fmt(t.tpt_persen)}% (TPT {int(t.tahun)})"
    u = load_umur()
    t = u[u.periode == u.periode.max()].nlargest(1, "jumlah_pengangguran").iloc[0]
    return t.golongan_umur, f"{fmt(t.jumlah_pengangguran, 0)} penganggur ({t.label})"


def regresi_sederhana(panel, tahun):
    """Regresi sederhana TPT ~ PDRB pada satu tahun (bukan efek tetap). Mengembalikan slope, intercept, p, n atau None."""
    from scipy import stats
    d = panel[panel.tahun == tahun].dropna(subset=["tpt_rata2", "pdrb_growth_persen"])
    if len(d) < 4:
        return None
    r = stats.linregress(d["pdrb_growth_persen"], d["tpt_rata2"])
    return dict(slope=r.slope, intercept=r.intercept, p=r.pvalue, n=len(d), r=r.rvalue)


def profil_provinsi(nama_prov):
    """Ringkasan satu provinsi: TPT terakhir dan peringkatnya, PDRB dan kenaikan UMP tahun terakhir yang tersedia."""
    sem = load_tpt_semester()
    panel = load_panel()
    p_akhir = sem.periode.max()
    s = sem[(sem.periode == p_akhir) & sem.tpt_persen.notna()].sort_values("tpt_persen", ascending=False).reset_index(drop=True)
    baris = s[s.provinsi_nama == nama_prov]
    out = dict(nama=nama_prov, periode=p_akhir)
    if len(baris):
        out["tpt"] = baris.iloc[0].tpt_persen
        out["peringkat"] = int(baris.index[0]) + 1
        out["dari"] = len(s)
    pn = panel[panel.provinsi_nama == nama_prov].sort_values("tahun")
    for kol in ("pdrb_growth_persen", "ump_yoy_persen"):
        v = pn.dropna(subset=[kol])
        out[kol] = (v.iloc[-1][kol], int(v.iloc[-1].tahun)) if len(v) else None
    return out


def catatan_intelijen():
    """Catatan Intelijen (dict) yang semuanya dihitung dari data."""
    r = ringkasan_nasional()
    reg = load_regresi()
    semua, tanpa = reg.iloc[0], reg.iloc[1]
    k = load_karirhub()
    tot = k.pencari_kerja.sum() / k.lowongan.sum()
    top3 = peringkat_provinsi(r["prov_periode"], 3)
    pend, pend_nilai = kelompok_tertinggi("Pendidikan")
    thn = int(load_pendidikan().tahun.max())
    return [
        dict(id=1, topik="Nasional", keyakinan="Tinggi",
             insight=f"TPT nasional turun dari {fmt(r['tpt_awal'])}% (Feb {r['periode_awal'].year}) menjadi {fmt(r['tpt_terakhir'])}% (Feb {r['periode_terakhir'].year}).",
             bukti="BPS Sakernas, TPT nasional (nasional_clean.csv).",
             batas="Angka nasional menyembunyikan perbedaan antarprovinsi dan kelompok."),
        dict(id=2, topik="Provinsi", keyakinan="Tinggi",
             insight=f"Provinsi dengan TPT tertinggi pada Feb {r['prov_periode'].year}: " + ", ".join(f"{a} ({fmt(b)}%)" for a, b in top3.itertuples(index=False)) + ".",
             bukti="BPS Sakernas, TPT provinsi semesteran (tpt_provinsi_semesteran_clean.csv).",
             batas="Sebagian provinsi baru tidak memiliki data pada semua periode; selisih antarprovinsi kecil dapat tidak bermakna."),
        dict(id=3, topik="Kelompok", keyakinan="Tinggi",
             insight=f"Pada {thn}, TPT tertinggi ada pada lulusan {pend} ({pend_nilai.split(' (')[0]}).",
             bukti="BPS Sakernas, TPT menurut pendidikan (tpt_pendidikan_clean.csv).",
             batas="Satu nilai per tahun; belum ada data 2026; tidak dipisah menurut wilayah."),
        dict(id=4, topik="Hubungan", keyakinan="Sedang",
             insight=f"TPT berasosiasi negatif dengan pertumbuhan PDRB antarprovinsi: koefisien {fmt(semua.koef, 3)} (p={fmt(semua.p, 3)}, n={int(semua.n)}); tanpa enam provinsi anomali {fmt(tanpa.koef, 3)} (p={fmt(tanpa.p, 3)}, n={int(tanpa.n)}).",
             bukti="Regresi efek tetap provinsi dan tahun, galat baku klaster provinsi (hasil_regresi_minggu6.csv).",
             batas="Asosiasi, bukan sebab-akibat; sensitif terhadap provinsi anomali dan data kosong."),
        dict(id=5, topik="Pasar kerja", keyakinan="Sedang",
             insight=f"Pasar kerja Karirhub 2025: sekitar {fmt(tot, 1)} pencari kerja per lowongan; rasio triwulanan {fmt(k.pencari_per_lowongan.iloc[0], 1)} (TW I) menjadi {fmt(k.pencari_per_lowongan.iloc[-1], 1)} (TW IV).",
             bukti="Kemnaker (Satu Data) via Goodstats (2026), karirhub_2025.csv.",
             batas="Hanya nasional dan satu tahun; sumber sekunder (media); definisi lowongan berbeda antarsumber."),
    ]


def rekomendasi():
    """Rekomendasi bersyarat, masing-masing menautkan nomor Catatan Intelijen sebagai dasar bukti."""
    c = {x["id"]: x for x in catatan_intelijen()}
    r = ringkasan_nasional()
    top3 = ", ".join(peringkat_provinsi(r["prov_periode"], 3).provinsi_nama)
    pend, _ = kelompok_tertinggi("Pendidikan")
    return [
        dict(teks=f"Jadikan {top3} provinsi prioritas pemantauan dan analisis lanjutan.", prioritas="Tinggi", dasar=[2]),
        dict(teks=f"Pertimbangkan lulusan {pend} sebagai kelompok sasaran prioritas analisis kebutuhan pelatihan dan penempatan.", prioritas="Tinggi", dasar=[3]),
        dict(teks="Jangan menjadikan pertumbuhan PDRB satu-satunya dasar menentukan prioritas wilayah; asosiasinya dengan TPT lemah dan sensitif terhadap data.", prioritas="Sedang", dasar=[4]),
        dict(teks="Gunakan rasio pencari kerja per lowongan hanya sebagai sinyal awal; lengkapi data per provinsi dan beberapa tahun sebelum dipakai untuk keputusan.", prioritas="Sedang", dasar=[5]),
    ]


def laporan_markdown():
    lines = ["# Ringkasan Intelijen Ketenagakerjaan", "", "## Catatan Intelijen"]
    for x in catatan_intelijen():
        lines += [f"{x['id']}. {x['insight']}", f"   - Bukti: {x['bukti']}", f"   - Tingkat keyakinan: {x['keyakinan']}", f"   - Keterbatasan: {x['batas']}"]
    lines += ["", "## Rekomendasi"]
    for x in rekomendasi():
        lines.append(f"- [{x['prioritas']}] {x['teks']} (dasar: Catatan {', '.join(map(str, x['dasar']))})")
    lines += ["", "Catatan: hubungan antarindikator adalah asosiasi, bukan sebab-akibat. Rekomendasi adalah pertimbangan analis dan perlu validasi."]
    return "\n".join(lines)


def laporan_pdf():
    """Laporan ringkas (PDF) berisi Catatan Intelijen dan rekomendasi. Mengembalikan bytes, atau None bila reportlab tidak ada."""
    try:
        from io import BytesIO
        from xml.sax.saxutils import escape
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
    except Exception:
        return None
    st = getSampleStyleSheet()
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title="Ringkasan Intelijen Ketenagakerjaan")
    el = [Paragraph("Ringkasan Intelijen Ketenagakerjaan", st["Title"]), Paragraph("Catatan Intelijen", st["Heading2"])]
    for x in catatan_intelijen():
        el.append(Paragraph(f"<b>#{x['id']}</b> {escape(x['insight'])}", st["BodyText"]))
        el.append(Paragraph(f"Bukti: {escape(x['bukti'])}<br/>Tingkat keyakinan: {x['keyakinan']}<br/>Keterbatasan: {escape(x['batas'])}", st["BodyText"]))
        el.append(Spacer(1, 8))
    el.append(Paragraph("Rekomendasi", st["Heading2"]))
    for x in rekomendasi():
        el.append(Paragraph(f"[{x['prioritas']}] {escape(x['teks'])} (dasar: Catatan {', '.join(map(str, x['dasar']))})", st["BodyText"]))
        el.append(Spacer(1, 4))
    el.append(Spacer(1, 8))
    el.append(Paragraph("Hubungan antarindikator adalah asosiasi, bukan sebab-akibat. Rekomendasi adalah pertimbangan analis dan perlu validasi.", st["Italic"]))
    doc.build(el)
    return buf.getvalue()
