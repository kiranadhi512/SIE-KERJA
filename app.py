"""Dashboard Intelijen Ekonomi Ketenagakerjaan (prototipe). Tata letak mengikuti wireframe Minggu 9.
Jalankan:  streamlit run app.py
"""
from pathlib import Path
import pandas as pd
import streamlit as st
import auth
import sie_data as sd
import ui
import validasi
import keputusan as kp
import koneksi

st.set_page_config(page_title="Dashboard SIE-KERJA", layout="wide")
st.markdown(ui.CSS, unsafe_allow_html=True)


@st.cache_data
def periksa_data():
    """Pemeriksaan kolom, tipe, rentang, duplikat, dan nilai kosong pada berkas CSV. Mode database hanya memeriksa berkas lokal yang tetap dipakai."""
    daftar = None if koneksi.sumber() == "csv" else ["platform_lowongan.csv"]
    return validasi.periksa_semua(daftar)


_HASIL_DATA = periksa_data()
_GALAT = validasi.galat_saja(_HASIL_DATA)
if _GALAT:
    st.error("Aplikasi tidak dapat dimulai karena berkas data bermasalah. Perbaiki berkas berikut lalu muat ulang halaman:")
    for h in _GALAT:
        st.markdown(f"**data/{h['berkas']}**")
        for g in h["galat"]:
            st.markdown(f"- {g}")
    st.stop()


@st.cache_data
def muat():
    tpt, pdrb = sd.load_nasional()
    return dict(tpt=tpt, pdrb=pdrb, sem=sd.load_tpt_semester(), panel=sd.load_panel(), umur=sd.load_umur(),
                pend=sd.load_pendidikan(), reg=sd.load_regresi(), karir=sd.load_karirhub(), komp=sd.load_kompetitor(),
                ring=sd.ringkasan_nasional(), cat=sd.catatan_intelijen(), rek=sd.rekomendasi(), pdf=sd.laporan_pdf())


D = muat()
SEM = D["sem"]
PERIODE = sorted(SEM["periode"].unique())
LABEL = {p: SEM.loc[SEM.periode == p, "label"].iloc[0] for p in PERIODE}
SEMUA_PROV = sorted(SEM["provinsi_nama"].unique())
PALET = ["#1e3a8a", "#059669", "#e8704a", "#f59e0b", "#7c3aed"]


def html(s):
    st.markdown(s, unsafe_allow_html=True)


HALAMAN = ["Ringkasan Nasional", "Tren & Provinsi", "Pasar & Kompetitor", "Hasil Intelijen & Rekomendasi", "Dukungan Keputusan", "Bandingkan Provinsi", "Unggah & Periksa Data", "Tentang & Metodologi"]
st.session_state.setdefault("nav", HALAMAN[0])


def buka(halaman, **state):
    """Callback tombol: pindah halaman dan (opsional) isi filter. Dipanggil sebelum halaman digambar ulang."""
    st.session_state["nav"] = halaman
    for k, v in state.items():
        st.session_state[k] = v


def tombol_buka(wadah, label, halaman, kunci, **state):
    wadah.button(label, key=kunci, on_click=buka, args=(halaman,), kwargs=state, use_container_width=True)


def grafik_garis(df, tebal=None, tinggi=300):
    """df berformat lebar (indeks = sumbu X). Garis 'tebal' (mis. Nasional) putus-putus. Altair bila ada, bila tidak grafik bawaan."""
    try:
        import altair as alt
        panjang = df.reset_index().melt(id_vars=df.index.name or "index", var_name="seri", value_name="nilai").dropna()
        x = df.index.name or "index"
        urut = [c for c in df.columns if c != tebal] + ([tebal] if tebal in df.columns else [])
        warna = alt.Scale(domain=urut, range=(PALET * 3)[:len(urut) - (1 if tebal in df.columns else 0)] + (["#111827"] if tebal in df.columns else []))
        dash = alt.condition(alt.datum.seri == tebal, alt.value([5, 4]), alt.value([1, 0])) if tebal else alt.value([1, 0])
        c = alt.Chart(panjang).mark_line(point=True).encode(
            x=alt.X(f"yearmonth({x}):O", title=None, axis=alt.Axis(format="%b %Y", labelAngle=-45)) if str(df.index.dtype).startswith("datetime") else alt.X(f"{x}:O", title=None),
            y=alt.Y("nilai:Q", title=None, scale=alt.Scale(zero=False)), color=alt.Color("seri:N", scale=warna, title=None),
            strokeDash=dash, tooltip=[x, "seri", alt.Tooltip("nilai:Q", format=".2f")]).properties(height=tinggi)
        st.altair_chart(c, use_container_width=True)
    except Exception:
        st.line_chart(df)


# ---------------------------------------------------------------- Akun
def halaman_masuk():
    html(ui.header("Dashboard SIE-KERJA", "Silakan masuk atau daftar untuk membuka dashboard", "Prototipe"))
    _, tengah, _ = st.columns([1, 1.4, 1])
    with tengah:
        with st.container(border=True):
            tm, td = st.tabs(["Masuk", "Daftar akun baru"])
            with tm:
                with st.form("form_masuk"):
                    em = st.text_input("Email", key="m_email")
                    sd_ = st.text_input("Sandi", type="password", key="m_sandi")
                    kirim = st.form_submit_button("Masuk", use_container_width=True)
                if kirim:
                    u = auth.masuk(em, sd_)
                    if u:
                        st.session_state["user"] = u
                        if u["peran"] == "Pencari kerja":
                            st.session_state["nav"] = HALAMAN[2]
                        st.rerun()
                    else:
                        st.error("Email atau sandi salah.")
            with td:
                with st.form("form_daftar"):
                    nm = st.text_input("Nama", key="d_nama")
                    em2 = st.text_input("Email", key="d_email")
                    pr_ = st.selectbox("Peran", auth.PERAN, key="d_peran")
                    s1 = st.text_input("Sandi (minimal 8 karakter)", type="password", key="d_s1")
                    s2 = st.text_input("Ulangi sandi", type="password", key="d_s2")
                    kirim2 = st.form_submit_button("Daftar", use_container_width=True)
                if kirim2:
                    ok, pesan = auth.daftar(em2, nm, s1, s2, pr_)
                    (st.success if ok else st.error)(pesan)
            st.caption("Prototipe kelas: sandi disimpan sebagai hash, tanpa verifikasi email dan tanpa fitur lupa sandi. "
                       "Data yang disimpan hanya nama, email, peran, dan provinsi favorit; akun dapat dihapus kapan saja.")


def keluar():
    st.session_state["user"] = None
    for k in ("p_prov", "r_klik", "i_prov"):
        st.session_state.pop(k, None)


def hapus():
    auth.hapus_akun(st.session_state["user"]["id"])
    keluar()


def favorit_jadikan(prov):
    u = st.session_state["user"]
    auth.simpan_favorit(u["id"], prov)
    u["provinsi_favorit"] = prov


def bar_akun():
    u = st.session_state["user"]
    k1, k2 = st.columns([5, 1])
    fav = f" · Provinsi favorit: {u['provinsi_favorit']}" if u.get("provinsi_favorit") else ""
    k1.caption(f"Masuk sebagai **{u['nama']}** ({u['peran']}){fav}")
    k2.button("Keluar", key="btn_keluar", on_click=keluar, use_container_width=True)
    with st.expander("Kelola akun"):
        st.caption("Menghapus akun menghapus nama, email, peran, dan provinsi favorit Anda dari database.")
        st.button("Hapus akun saya", key="btn_hapus", on_click=hapus)


# ---------------------------------------------------------------- Halaman 1
def tab_ringkasan():
    r = D["ring"]
    with st.expander("Cara membaca dashboard ini dan arti istilah"):
        st.markdown("""
- **TPT (Tingkat Pengangguran Terbuka)**: persentase angkatan kerja yang menganggur dan sedang mencari kerja. Makin rendah makin baik.
- **Poin**: selisih dua persentase. TPT 5,0% ke 4,7% berarti turun 0,3 poin.
- **Sakernas**: survei angkatan kerja BPS, dilaksanakan Februari dan Agustus.
- **Pencari per lowongan**: jumlah pencari kerja dibagi jumlah lowongan. Makin besar, persaingan makin ketat.
- **Keyakinan T / S / R**: Tinggi (data resmi langsung), Sedang (sekunder atau statistik terbatas), Rendah (klaim atau berita).
- **Asosiasi bukan sebab-akibat**: hubungan statistik antarindikator tidak membuktikan satu menyebabkan yang lain.
- **Cara menjelajah**: ubah filter di tiap halaman, pilih provinsi pada daftar "Profil cepat", dan gunakan tombol "Buka ..." untuk berpindah halaman dengan filter terisi.
""")
    with st.container(border=True):
        html(ui.judul("Filter Parameter Analisis"))
        f1, f2, f3, f4 = st.columns([1.2, 1, 1, 1])
        i1, i2 = f1.select_slider("Periode analisis", options=list(range(len(PERIODE))), value=(0, len(PERIODE) - 1),
                                  format_func=lambda i: LABEL[PERIODE[i]], key="r_periode")
        a, b = PERIODE[i1], PERIODE[i2]
        prov = f2.selectbox("Cakupan wilayah", ["Semua Provinsi"] + SEMUA_PROV, key="r_prov")
        kel = f3.selectbox("Demografi", ["Pendidikan", "Umur"], key="r_kel")
        tabel = SEM[(SEM.periode >= a) & (SEM.periode <= b)]
        f4.download_button("Unduh data ringkasan (CSV)", tabel.drop(columns=["label"]).to_csv(index=False).encode("utf-8"),
                           "tpt_provinsi_terfilter.csv", "text/csv", use_container_width=True)
    nama_kel, nilai_kel = sd.kelompok_tertinggi(kel)
    sel = r["tpt_terakhir"] - r["tpt_sebelumnya"]
    k1, k2, k3, k4 = st.columns(4)
    k1.markdown(ui.kpi(f"TPT nasional (Feb {r['periode_terakhir'].year})", f"{sd.fmt(r['tpt_terakhir'])}%",
                       "dari Feb tahun lalu", ui.NAVY, f"{sd.fmt(sel)} poin", baik=sel < 0), unsafe_allow_html=True)
    k2.markdown(ui.kpi("Provinsi tertinggi", f"{sd.fmt(r['prov_tertinggi_tpt'])}%", r["prov_tertinggi"], ui.RED), unsafe_allow_html=True)
    k3.markdown(ui.kpi(f"Kelompok tertinggi ({kel.lower()})", nama_kel, nilai_kel, ui.ORANGE), unsafe_allow_html=True)
    rasio = D["karir"].pencari_kerja.sum() / D["karir"].lowongan.sum()
    k4.markdown(ui.kpi("Pencari / lowongan", f"{sd.fmt(rasio, 1)} : 1", "pencari kerja per lowongan, Karirhub 2025", ui.NAVY), unsafe_allow_html=True)
    tren = "turun" if sel < 0 else "naik"
    st.caption(f"Arti angka: TPT nasional {tren} {sd.fmt(abs(sel))} poin dibanding Februari tahun lalu. "
               f"Provinsi tertinggi ({r['prov_tertinggi']}) berada {sd.fmt(r['prov_tertinggi_tpt'] - r['tpt_terakhir'])} poin di atas rata-rata nasional. "
               f"Rasio pencari/lowongan 2025 berarti kira-kira {sd.fmt(rasio, 0)} pencari kerja bersaing untuk setiap lowongan di Karirhub.")
    kiri, kanan = st.columns([1.15, 1])
    with kiri.container(border=True):
        html(ui.judul("Tren TPT nasional per semester", "Februari dan Agustus; garis putus-putus adalah rata-rata periode terpilih"))
        n = D["tpt"][(D["tpt"].periode >= a) & (D["tpt"].periode <= b)].set_index("periode")["nilai"].rename("Nasional")
        g = n.to_frame()
        g["Rata-rata"] = n.mean()
        if prov != "Semua Provinsi":
            g[prov] = SEM[(SEM.provinsi_nama == prov) & (SEM.periode >= a) & (SEM.periode <= b)].set_index("periode")["tpt_persen"]
        grafik_garis(g, tebal="Rata-rata")
        st.caption("Sumber: BPS Sakernas. Agustus 2026 belum tersedia.")
    with kanan.container(border=True):
        top = sd.peringkat_provinsi(b, 10)
        html(ui.judul("Peringkat provinsi", f"10 provinsi dengan TPT tertinggi, {LABEL[b]}"))
        html(ui.ranking([(x.provinsi_nama, x.tpt_persen, f"{sd.fmt(x.tpt_persen)}%") for x in top.itertuples()],
                        sorot=None if prov == "Semua Provinsi" else prov))
    with st.container(border=True):
        html(ui.judul("Profil cepat provinsi", "Pilih provinsi untuk melihat ringkasan, lalu buka grafik atau catatannya"))
        c1, c2 = st.columns([1, 2])
        fav = (st.session_state.get("user") or {}).get("provinsi_favorit")
        if fav in SEMUA_PROV:
            st.session_state.setdefault("r_klik", fav)
        pil = c1.selectbox("Provinsi", list(top.provinsi_nama) + [x for x in SEMUA_PROV if x not in set(top.provinsi_nama)], key="r_klik")
        p = sd.profil_provinsi(pil)
        m1, m2, m3 = c2.columns(3)
        m1.metric(f"TPT {LABEL[PERIODE[-1]]}", f"{sd.fmt(p['tpt'])}%" if "tpt" in p else "n/a",
                  f"peringkat {p['peringkat']} dari {p['dari']}" if "tpt" in p else None, delta_color="off")
        m2.metric("Pertumbuhan PDRB", f"{sd.fmt(p['pdrb_growth_persen'][0])}%" if p["pdrb_growth_persen"] else "n/a",
                  str(p["pdrb_growth_persen"][1]) if p["pdrb_growth_persen"] else None, delta_color="off")
        m3.metric("Kenaikan UMP", f"{sd.fmt(p['ump_yoy_persen'][0])}%" if p["ump_yoy_persen"] else "n/a",
                  str(p["ump_yoy_persen"][1]) if p["ump_yoy_persen"] else None, delta_color="off")
        b1, b2 = st.columns(2)
        c1.button("Jadikan provinsi favorit", key="btn_fav", on_click=favorit_jadikan, args=(pil,), use_container_width=True)
        tombol_buka(b1, f"Buka tren {pil} di Tren & Provinsi", HALAMAN[1], "go_prov", p_prov=[pil], p_ind="TPT (%)")
        tombol_buka(b2, f"Buka catatan intelijen untuk {pil}", HALAMAN[3], "go_cat", i_prov=pil)
    sem_ini = SEM[SEM.periode == b].set_index("provinsi_nama")["tpt_persen"]
    idx = PERIODE.index(b)
    if idx > 0:
        sem_lalu = SEM[SEM.periode == PERIODE[idx - 1]].set_index("provinsi_nama")["tpt_persen"]
        dlt = (sem_ini - sem_lalu).dropna().sort_values()
        if len(dlt) >= 6:
            with st.expander(f"Provinsi dengan perubahan TPT terbesar ({LABEL[PERIODE[idx - 1]]} ke {LABEL[b]})"):
                u, n_ = st.columns(2)
                u.markdown("**Turun terbesar**")
                for nm, v in dlt.head(3).items():
                    u.markdown(f"- {nm}: {sd.fmt(v)} poin")
                n_.markdown("**Naik terbesar**")
                for nm, v in dlt.tail(3)[::-1].items():
                    n_.markdown(f"- {nm}: +{sd.fmt(v)} poin")
                st.caption("Perubahan dibanding semester sebelumnya; dipengaruhi musiman Februari dan Agustus.")
    c = D["cat"]
    html(ui.insight_box([c[0]["insight"], c[1]["insight"]], "Tinggi", "BPS Sakernas", LABEL[PERIODE[-1]]))


# ---------------------------------------------------------------- Halaman 2
def tab_provinsi():
    panel = D["panel"]
    tahun_opsi = sorted(panel["tahun"].unique())
    with st.container(border=True):
        html(ui.judul("Parameter analisis"))
        f1, f2, f3, f4 = st.columns([1, 1.6, 1, 1])
        indikator = f1.selectbox("Indikator utama", ["TPT (%)", "Pertumbuhan PDRB (%)", "Kenaikan UMP (%)"], key="p_ind")
        st.caption("Tip: pilih provinsi, lalu arahkan kursor ke titik atau garis untuk melihat nilainya.")
        fav = (st.session_state.get("user") or {}).get("provinsi_favorit")
        st.session_state.setdefault("p_prov", [fav] if fav in SEMUA_PROV else list(sd.peringkat_provinsi(PERIODE[-1], 3).provinsi_nama))
        pr = f2.multiselect("Provinsi (pilih 1–5)", SEMUA_PROV, max_selections=5, key="p_prov")
        t1, t2 = f3.select_slider("Periode (tahun)", options=tahun_opsi, value=(tahun_opsi[0], tahun_opsi[-1]), key="p_thn")
        kel = f4.selectbox("Kelompok", ["Pendidikan", "Umur"], key="p_kel")
    kiri, kanan = st.columns(2)
    with kiri.container(border=True):
        html(ui.judul(f"Grafik garis: tren {indikator.split(' (')[0]}", "Provinsi terpilih dan garis dasar nasional"))
        if not pr:
            st.info("Pilih minimal satu provinsi.")
        elif indikator == "TPT (%)":
            s = SEM[(SEM.provinsi_nama.isin(pr)) & (SEM.periode.dt.year >= t1) & (SEM.periode.dt.year <= t2)]
            g = s.pivot_table(index="periode", columns="provinsi_nama", values="tpt_persen")
            g["Nasional"] = D["tpt"].set_index("periode")["nilai"].reindex(g.index)
            grafik_garis(g, tebal="Nasional")
        else:
            kol = "pdrb_growth_persen" if indikator.startswith("Pertumbuhan") else "ump_yoy_persen"
            s = panel[(panel.provinsi_nama.isin(pr)) & (panel.tahun >= t1) & (panel.tahun <= t2)]
            g = s.pivot_table(index="tahun", columns="provinsi_nama", values=kol)
            if kol == "pdrb_growth_persen":
                g["Nasional"] = D["pdrb"].set_index("tahun")["nilai"].reindex(g.index)
            grafik_garis(g, tebal="Nasional" if "Nasional" in g.columns else None)
            st.caption("Nilai kosong tampil sebagai garis terputus; tidak diisi angka pengganti.")
    with kanan.container(border=True):
        sub = panel[panel.tahun == t2].dropna(subset=["tpt_rata2", "pdrb_growth_persen"])[
            ["provinsi_nama", "tpt_rata2", "pdrb_growth_persen"]].rename(columns={"pdrb_growth_persen": "pdrb", "tpt_rata2": "tpt"})
        rg = sd.regresi_sederhana(panel, t2)
        lencana = ui.pill(f"n = {rg['n']} | p-value = {sd.fmt(rg['p'], 3)} | r = {sd.fmt(rg['r'], 2)}", "blue") if rg else ""
        html(ui.judul(f"Diagram titik: TPT vs pertumbuhan PDRB, {t2}", "Satu titik per provinsi; titik berwarna = provinsi terpilih") + lencana)
        try:
            if len(sub) < 3:
                raise ValueError("data kurang")
            import altair as alt
            sub = sub.assign(pilih=sub["provinsi_nama"].isin(pr).map({True: "Terpilih", False: "Lainnya"}))
            dasar = alt.Chart(sub).encode(x=alt.X("pdrb:Q", title="Pertumbuhan PDRB (%)", scale=alt.Scale(zero=False)),
                                          y=alt.Y("tpt:Q", title="TPT rata-rata (%)", scale=alt.Scale(zero=False)))
            titik = dasar.mark_circle(size=80).encode(
                color=alt.Color("pilih:N", scale=alt.Scale(domain=["Terpilih", "Lainnya"], range=["#e8704a", "#94a3b8"]), legend=None),
                tooltip=["provinsi_nama", alt.Tooltip("pdrb:Q", format=".2f"), alt.Tooltip("tpt:Q", format=".2f")])
            garis = dasar.transform_regression("pdrb", "tpt").mark_line(color="#dc2626", strokeDash=[5, 4])
            st.altair_chart((titik + garis).properties(height=300), use_container_width=True)
        except Exception:
            st.scatter_chart(sub, x="pdrb", y="tpt")
        if rg:
            st.caption(f"Regresi sederhana satu tahun: kemiringan {sd.fmt(rg['slope'], 3)}. Bukan efek tetap; hasil utama ada di Catatan Intelijen #4.")
    with st.container(border=True):
        tb = panel[(panel.tahun == t2)][["provinsi_nama", "tpt_rata2", "tpt_yoy", "pdrb_growth_persen", "ump_yoy_persen"]].copy()
        tb["lengkap"] = tb[["tpt_rata2", "pdrb_growth_persen", "ump_yoy_persen"]].notna().all(axis=1).map({True: "Lengkap", False: "Data terbatas"})
        semua = tb.rename(columns={"provinsi_nama": "Provinsi", "tpt_rata2": "TPT (%)", "tpt_yoy": "Δ TPT", "pdrb_growth_persen": "PDRB (%)",
                                   "ump_yoy_persen": "Δ UMP (%)", "lengkap": "Catatan data"})
        html(ui.judul(f"Tabel perbandingan provinsi, {t2}", "TPT dan Δ TPT adalah rata-rata Feb dan Agu; kosong berarti data tidak tersedia"))
        tampil = semua[semua["Provinsi"].isin(pr)] if pr else semua
        st.dataframe(tampil.round(2), hide_index=True, use_container_width=True,
                     column_config={c: st.column_config.NumberColumn(format="%.2f") for c in ["TPT (%)", "Δ TPT", "PDRB (%)", "Δ UMP (%)"]})
        a1, a2 = st.columns([3, 1])
        a1.caption(f"Menampilkan {len(tampil)} dari {len(semua)} provinsi.")
        a2.download_button("Unduh CSV (38 provinsi)", semua.round(3).to_csv(index=False).encode("utf-8"), "provinsi_tahun.csv", "text/csv")
    with st.container(border=True):
        html(ui.judul(f"Kelompok rentan: {kel.lower()}"))
        if kel == "Pendidikan":
            p = D["pend"].pivot_table(index="tahun", columns="tingkat_pendidikan", values="tpt_persen")
            grafik_garis(p, tinggi=240)
        else:
            u = D["umur"]
            pil = u["periode"].max()
            st.bar_chart(u[u.periode == pil].set_index("golongan_umur")["jumlah_pengangguran"])
            st.caption(f"Jumlah penganggur (orang), {u[u.periode == pil].label.iloc[0]}; bukan tingkat pengangguran.")
    html(ui.note("Catatan metodologis", "Hubungan antarindikator dibaca sebagai asosiasi korelasi statistik, bukan pembuktian sebab-akibat. "
                 "Tingkat keyakinan hasil regresi: Sedang. Provinsi dengan data kosong ditandai 'Data terbatas'."))


# ---------------------------------------------------------------- Halaman 3
def tab_pasar():
    k = D["karir"].reset_index(drop=True)
    with st.container(border=True):
        pil = st.selectbox("Periode analisis", ["Semua triwulan 2025"] + list(k.periode), key="m_per")
    if pil.startswith("Semua"):
        s, sebelum = k, None
    else:
        i = int(k.index[k.periode == pil][0])
        s, sebelum = k.iloc[[i]], (k.iloc[i - 1] if i > 0 else None)

    def delta(kol):
        if sebelum is None:
            return None, None
        v = (s[kol].iloc[0] / sebelum[kol] - 1) * 100
        return f"{'+' if v >= 0 else ''}{sd.fmt(v, 1)}% vs {sebelum.periode}", None

    rasio = s.pencari_kerja.sum() / s.lowongan.sum()
    a, b, c = st.columns(3)
    da, _ = delta("lowongan")
    db, _ = delta("pencari_kerja")
    a.markdown(ui.kpi("Total lowongan", sd.fmt(s.lowongan.sum(), 0), da or "jumlah TW I–IV 2025"), unsafe_allow_html=True)
    b.markdown(ui.kpi("Total pencari kerja", sd.fmt(s.pencari_kerja.sum(), 0), db or "jumlah TW I–IV 2025"), unsafe_allow_html=True)
    c.markdown(ui.kpi_rasio("Pencari kerja per lowongan", f"{sd.fmt(rasio, 1)}x", "pencari kerja bersaing per lowongan",
                            100 * rasio / k.pencari_per_lowongan.max(), f"Skala: rasio tertinggi 2025 = {sd.fmt(k.pencari_per_lowongan.max(), 1)}x"),
               unsafe_allow_html=True)
    kiri, kanan = st.columns(2)
    with kiri.container(border=True):
        html(ui.judul("Grafik batang: lowongan vs pencari kerja", "Per triwulan 2025"))
        try:
            import altair as alt
            pj = k.melt(id_vars="periode", value_vars=["lowongan", "pencari_kerja"], var_name="seri", value_name="jumlah")
            st.altair_chart(alt.Chart(pj).mark_bar().encode(
                x=alt.X("periode:N", title=None, sort=list(k.periode)), y=alt.Y("jumlah:Q", title=None), xOffset="seri:N",
                color=alt.Color("seri:N", scale=alt.Scale(domain=["lowongan", "pencari_kerja"], range=["#1e3a8a", "#94a3c0"]), title=None),
                tooltip=["periode", "seri", "jumlah"]).properties(height=280), use_container_width=True)
        except Exception:
            st.bar_chart(k.set_index("periode")[["lowongan", "pencari_kerja"]])
    with kanan.container(border=True):
        html(ui.judul("Grafik garis: rasio keketatan", "Pencari kerja per satu lowongan"))
        st.line_chart(k.set_index("periode")["pencari_per_lowongan"], height=280)
    puncak = k.loc[k.pencari_per_lowongan.idxmax(), "periode"]
    st.caption(f"Arti grafik: rasio paling ketat terjadi pada {puncak}; makin tinggi garis, makin sulit pencari kerja mendapat lowongan.")
    st.caption("Sumber: Kemnaker (Satu Data) via Goodstats (2026). Jumlah empat triwulan sama dengan total yang disebut sumber "
               "(104.691 lowongan; 987.204 pencari kerja). Data hanya nasional dan tahun 2025.")
    with st.container(border=True):
        html(ui.judul("Matriks platform dan kompetitor", f"{len(D['komp'])} platform dipantau; n/a = data tidak ditemukan, bukan nol"))
        html(ui.matriks(D["komp"]))
        pilih = st.selectbox("Lihat detail platform", list(D["komp"].iloc[:, 0]), key="m_plat")
        row = D["komp"][D["komp"].iloc[:, 0] == pilih].iloc[0]
        with st.expander(f"Detail {pilih}", expanded=True):
            for kol in D["komp"].columns[1:]:
                st.markdown(f"**{kol.replace('_', ' ').capitalize()}:** {row[kol]}")
            st.caption("Tautan ke situs platform ada pada bagian Rekomendasi platform lowongan di bawah.")
    with st.container(border=True):
        html(ui.judul("Rekomendasi platform lowongan", "Pertimbangan analis berdasarkan fitur platform; bukan hasil model dan bukan jaminan lowongan"))
        semua = sd.load_platform()
        opsi = sorted({t for x in semua["profil"] for t in x.split(";")})
        profil = st.selectbox("Profil atau kebutuhan pencari kerja", ["Semua profil"] + opsi, key="m_profil")
        hasil = sd.rekomendasi_platform(profil)
        if len(hasil) == 0:
            st.info("Tidak ada platform untuk profil ini.")
        for j in range(0, len(hasil), 3):
            kolom = st.columns(3)
            for kol, x in zip(kolom, hasil.iloc[j:j + 3].itertuples()):
                with kol.container(border=True):
                    st.markdown(f"**{x.pemain}**")
                    st.caption(x.alasan)
                    st.caption("Cocok untuk: " + x.profil.replace(";", ", "))
                    st.link_button("Buka situs", x.url, use_container_width=True)
        st.caption("Tautan membuka situs resmi masing-masing platform di tab baru. Dashboard ini tidak menampilkan lowongan langsung.")
    html(ui.note("Catatan", "Pangsa pasar resmi tidak tersedia; kunjungan situs hanya proksi dan tidak sebanding antarplatform."))


# ---------------------------------------------------------------- Halaman 4
def tab_intelijen():
    st.markdown(f"**ANALISIS BERJALAN: data hingga {LABEL[PERIODE[-1]]}**")
    kiri, kanan = st.columns([2.2, 1])
    with kanan:
        with st.container(border=True):
            html(ui.judul("Filter parameter data"))
            topik = st.selectbox("Topik", ["Semua", "Nasional", "Provinsi", "Kelompok", "Hubungan", "Pasar kerja"], key="i_top")
            prov = st.selectbox("Provinsi", ["Nasional (38 provinsi)"] + SEMUA_PROV, key="i_prov")
            yakin = st.selectbox("Tingkat keyakinan", ["Semua [T / S / R]", "Tinggi", "Sedang", "Rendah"], key="i_yak")
        with st.container(border=True):
            html(ui.judul("Opsi unduh dan laporan"))
            if D["pdf"]:
                st.download_button("Unduh laporan (PDF)", D["pdf"], "ringkasan_intelijen.pdf", "application/pdf", use_container_width=True)
            st.download_button("Unduh laporan (Markdown)", sd.laporan_markdown().encode("utf-8"), "ringkasan_intelijen.md", "text/markdown", use_container_width=True)
            st.download_button("Data pendukung (CSV)", D["panel"].to_csv(index=False).encode("utf-8"), "dataset_terintegrasi_provinsi_tahun.csv", "text/csv", use_container_width=True)
        with st.expander("Hasil regresi efek tetap (Minggu 6)"):
            st.dataframe(D["reg"].rename(columns={"model": "Model", "variabel": "Variabel", "koef": "Koefisien", "se": "Galat baku",
                                                 "p": "p-value", "n": "n", "provinsi": "Provinsi"}), hide_index=True)
        with st.expander("Sumber data dan keterbatasan"):
            st.markdown("""
- Sumber: BPS Sakernas dan PDRB; UMP dari Kemnaker/SK Gubernur (disusun kelompok); Karirhub via Goodstats.
- Nilai kosong ditandai kosong; provinsi baru (Papua Selatan, Tengah, Pegunungan, Barat Daya) tidak punya data lengkap.
- Kenaikan UMP dihitung ulang dari UMP; kosong bila UMP salah satu tahun kosong.
- Realisasi investasi (PMA/PMDN) belum diperoleh sehingga tidak dianalisis. Tidak ada prediksi.
- Keyakinan: Tinggi (data resmi langsung), Sedang (sekunder atau statistik terbatas), Rendah (klaim perusahaan atau berita).
""")
    with kiri:
        cat = [c for c in D["cat"] if (topik == "Semua" or c["topik"] == topik) and (yakin.startswith("Semua") or c["keyakinan"] == yakin)]
        if prov != "Nasional (38 provinsi)":
            p = sd.profil_provinsi(prov)
            baris = [f"TPT {LABEL[PERIODE[-1]]}: " + (f"{sd.fmt(p['tpt'])}% (peringkat {p['peringkat']} dari {p['dari']})" if "tpt" in p else "tidak tersedia")]
            for kol, nm in (("pdrb_growth_persen", "Pertumbuhan PDRB"), ("ump_yoy_persen", "Kenaikan UMP")):
                v = p[kol]
                baris.append(f"{nm}: " + (f"{sd.fmt(v[0])}% ({v[1]})" if v else "tidak tersedia"))
            html(ui.note(f"Profil {prov}", "  ·  ".join(baris), "info"))
        if not cat:
            st.info("Tidak ada catatan untuk filter ini.")
        tujuan = {"Nasional": HALAMAN[0], "Provinsi": HALAMAN[0], "Kelompok": HALAMAN[1], "Hubungan": HALAMAN[1], "Pasar kerja": HALAMAN[2]}
        for i in range(0, len(cat), 2):
            cols = st.columns(2)
            for col, c in zip(cols, cat[i:i + 2]):
                col.markdown(ui.kartu_catatan(c), unsafe_allow_html=True)
                tombol_buka(col, f"Buka grafik terkait (#{c['id']}, {c['topik']})", tujuan.get(c["topik"], HALAMAN[0]), f"go_c{c['id']}")
        html(ui.rekomendasi(D["rek"]))

# ---------------------------------------------------------------- Halaman 5
def tab_bandingkan():
    panel = D["panel"]
    html(ui.judul("Bandingkan dua provinsi", "Pilih dua provinsi dan tahun untuk melihat indikator berdampingan"))
    with st.container(border=True):
        c1, c2, c3 = st.columns(3)
        pa = c1.selectbox("Provinsi A", SEMUA_PROV, index=SEMUA_PROV.index("Aceh") if "Aceh" in SEMUA_PROV else 0, key="c_a")
        pb = c2.selectbox("Provinsi B", SEMUA_PROV, index=SEMUA_PROV.index("Jawa Barat") if "Jawa Barat" in SEMUA_PROV else 1, key="c_b")
        tahun = c3.selectbox("Tahun", sorted(panel["tahun"].unique(), reverse=True), key="c_thn")
    if pa == pb:
        st.info("Pilih dua provinsi yang berbeda.")
        return

    def nilai(p, kol):
        v = panel[(panel.provinsi_nama == p) & (panel.tahun == tahun)][kol].dropna()
        return float(v.iloc[0]) if len(v) else None

    baris = [("TPT rata-rata (%)", "tpt_rata2", True), ("Perubahan TPT (poin)", "tpt_yoy", True),
             ("Pertumbuhan PDRB (%)", "pdrb_growth_persen", False), ("Kenaikan UMP (%)", "ump_yoy_persen", False)]
    with st.container(border=True):
        kiri, tengah, kanan = st.columns([1.2, 1, 1])
        kiri.markdown("**Indikator**")
        tengah.markdown(f"**{pa}**")
        kanan.markdown(f"**{pb}**")
        for nama, kol, rendah_baik in baris:
            va, vb = nilai(pa, kol), nilai(pb, kol)
            kiri.write(nama)
            tengah.write(sd.fmt(va) if va is not None else "n/a")
            kanan.write(sd.fmt(vb) if vb is not None else "n/a")
        ta, tb = nilai(pa, "tpt_rata2"), nilai(pb, "tpt_rata2")
        if ta is not None and tb is not None:
            lebih = pa if ta > tb else pb
            st.markdown(f"**Ringkasan:** TPT {lebih} lebih tinggi {sd.fmt(abs(ta - tb))} poin pada {tahun}. "
                        "Ini perbandingan angka, bukan penjelasan penyebab.")
        else:
            st.caption("Salah satu provinsi tidak punya data TPT tahun ini.")
        st.caption("n/a berarti data tidak tersedia, bukan nol.")
    with st.container(border=True):
        html(ui.judul("Tren TPT per semester", f"{pa} dan {pb} dibanding nasional"))
        g = SEM[SEM.provinsi_nama.isin([pa, pb])].pivot_table(index="periode", columns="provinsi_nama", values="tpt_persen")
        g["Nasional"] = D["tpt"].set_index("periode")["nilai"].reindex(g.index)
        grafik_garis(g, tebal="Nasional")
    tombol_buka(st, "Tambahkan keduanya ke Tren & Provinsi", HALAMAN[1], "go_cmp", p_prov=[pa, pb], p_ind="TPT (%)")


# ---------------------------------------------------------------- Halaman 6
def tab_tentang():
    u = st.session_state["user"]
    html(ui.judul("Tentang dashboard", "Tujuan, sumber, metode, dan batasan"))
    with st.container(border=True):
        st.markdown("""
**Tujuan.** Prototipe sistem intelijen ekonomi untuk membaca dinamika ketenagakerjaan dan tingkat pengangguran di Indonesia
(pemangku kepentingan: Kemnaker). Proyek mahasiswa Kelompok 4, kelas F7A5, mata kuliah Intelijen Ekonomi.

**Sumber data.**
- BPS Sakernas: TPT nasional, provinsi (Februari dan Agustus), pendidikan, dan umur; PDRB provinsi.
- UMP provinsi: Kemnaker dan SK Gubernur, disusun kelompok.
- Dataset terintegrasi provinsi-tahun 2021–2025 (178 baris) dibangun oleh `integrasi.py` dari tabel TPT, PDRB, dan UMP dengan kunci provinsi + tahun (Minggu 11).
- Karirhub (Kemnaker) via Goodstats: lowongan dan pencari kerja per triwulan 2025.
- Matriks kompetitor: sumber publik (lihat lampiran Minggu 7).
- Semua file ada di folder `data/`; data ini statis, bukan data langsung.

**Cara menghitung.**
- TPT tahunan provinsi = rata-rata Februari dan Agustus; perubahan TPT = selisih antartahun.
- Kenaikan UMP dihitung ulang dari nilai UMP, dan kosong bila UMP salah satu tahun kosong.
- Pencari per lowongan = jumlah pencari kerja dibagi jumlah lowongan.
- Regresi efek tetap (Minggu 6): TPT terhadap pertumbuhan PDRB, koefisien -0,054 (p = 0,112, n = 178); tanpa 6 provinsi anomali -0,164 (p = 0,041, n = 151). Dibaca sebagai asosiasi, bukan sebab-akibat.

**Batasan.**
- Realisasi investasi belum diperoleh, jadi tidak dianalisis. Tidak ada prediksi.
- Data pasar kerja hanya nasional dan tahun 2025; Agustus 2026 belum tersedia.
- Provinsi baru (Papua Selatan, Tengah, Pegunungan, Barat Daya) tidak punya data lengkap.
- Kunjungan situs kompetitor hanya proksi dan tidak sebanding antarplatform.
- Bukan publikasi resmi BPS atau Kemnaker.
""")
    with st.container(border=True):
        html(ui.judul("Pemeriksaan data saat dimuat", f"Sumber data aktif: {koneksi.sumber()}. Galat pada berkas yang dipakai menghentikan aplikasi; peringatan hanya ditampilkan"))
        st.dataframe(pd.DataFrame([dict(Berkas=h["berkas"], Status=h["status"], Baris=h["baris"],
                                        **{"Dipakai aplikasi": "Ya" if h["dipakai"] else "Tidak"},
                                        Catatan="; ".join(h["galat"] + h["peringatan"]) or "–") for h in _HASIL_DATA]),
                     hide_index=True, use_container_width=True)
        st.caption("Pemeriksaan: berkas ada dan terbaca, kolom wajib lengkap, kolom angka benar-benar angka, nilai dalam rentang wajar "
                   "(mis. TPT 0–100), duplikat, dan nilai kosong. Nilai kosong tidak diisi angka pengganti.")
    with st.container(border=True):
        html(ui.judul("Laporkan data keliru atau beri masukan", "Laporan tersimpan di database dan dapat Anda lihat di bawah"))
        with st.form("form_umpan"):
            h = st.selectbox("Halaman terkait", HALAMAN[:-1], key="u_hal")
            j = st.selectbox("Jenis", ["Data keliru", "Saran fitur", "Tampilan bermasalah", "Lainnya"], key="u_jenis")
            p = st.text_area("Pesan", max_chars=1000, key="u_pesan")
            kirim = st.form_submit_button("Kirim")
        if kirim:
            ok, pesan = auth.tambah_umpan_balik(u["id"], h, j, p)
            (st.success if ok else st.error)(pesan)
        riwayat = auth.umpan_balik_saya(u["id"])
        if riwayat:
            st.markdown(f"**Laporan Anda ({len(riwayat)})**")
            st.dataframe(pd.DataFrame(riwayat).rename(columns={"halaman": "Halaman", "jenis": "Jenis", "pesan": "Pesan", "dibuat": "Waktu (UTC)"}),
                         hide_index=True, use_container_width=True)

# ---------------------------------------------------------------- Halaman: Unggah data
CONTOH = Path(__file__).parent / "data" / "contoh"
BATAS_MB = 5


def tab_unggah():
    html(ui.judul("Unggah dan periksa dataset", "Unggah CSV berisi TPT per provinsi; aplikasi memeriksa kolom wajib, menampilkan pratinjau, grafik, dan ringkasan"))
    with st.container(border=True):
        st.markdown("**Kolom wajib:** `provinsi` dan `tpt_persen` (angka 0–100). Kolom lain, misalnya `periode`, boleh ada dan akan tampil di pratinjau. "
                    f"Format CSV, maksimal {BATAS_MB} MB. File tidak disimpan di server; hanya dibaca selama sesi ini.")
        c1, c2, c3 = st.columns(3)
        for kol, nama, label in [(c1, "contoh_valid.csv", "Unduh contoh file valid"),
                                 (c2, "contoh_tidak_valid_kolom.csv", "Unduh contoh: kolom hilang"),
                                 (c3, "contoh_tidak_valid_nilai.csv", "Unduh contoh: nilai salah")]:
            kol.download_button(label, (CONTOH / nama).read_bytes(), file_name=nama, mime="text/csv", key=f"dl_{nama}", use_container_width=True)
        f = st.file_uploader("Pilih berkas CSV", type=["csv"], key="u_file")
    if f is None:
        st.info("Belum ada berkas. Unduh salah satu contoh di atas, lalu unggah untuk mencoba input valid dan tidak valid.")
        return
    if f.size > BATAS_MB * 1024 * 1024:
        st.error(f"Berkas terlalu besar ({f.size / 1024 / 1024:.1f} MB). Batas {BATAS_MB} MB.")
        return
    try:
        mentah = pd.read_csv(f, sep=None, engine="python", encoding="utf-8-sig")
    except Exception as ex:
        st.error(f"Berkas tidak dapat dibaca sebagai CSV ({type(ex).__name__}). Pastikan formatnya CSV berencoding UTF-8.")
        return
    with st.container(border=True):
        html(ui.judul("Ringkasan berkas"))
        m1, m2, m3 = st.columns(3)
        m1.metric("Jumlah baris", f"{len(mentah):,}".replace(",", "."))
        m2.metric("Jumlah kolom", len(mentah.columns))
        m3.metric("Nama berkas", f.name)
        st.markdown("**Pratinjau (10 baris pertama):**")
        st.dataframe(mentah.head(10), hide_index=True, use_container_width=True)
    bersih, galat, peringatan = validasi.periksa_unggahan(mentah, SEMUA_PROV)
    with st.container(border=True):
        html(ui.judul("Hasil pemeriksaan"))
        if galat:
            st.error("Berkas tidak lolos pemeriksaan:")
            for g in galat:
                st.markdown(f"- {g}")
            st.caption("Perbaiki berkas lalu unggah ulang. Grafik dan ringkasan tidak ditampilkan dari data yang tidak valid.")
            return
        st.success(f"Berkas lolos pemeriksaan: {len(bersih)} baris dipakai.")
        for p in peringatan:
            st.warning(p)
    rata = bersih.groupby("provinsi")["tpt_persen"].mean().sort_values(ascending=False)
    with st.container(border=True):
        html(ui.judul("Grafik: provinsi dengan TPT tertinggi", "Sepuluh provinsi teratas dari berkas yang diunggah"))
        try:
            st.bar_chart(rata.head(10), horizontal=True)
        except TypeError:  # Streamlit lama tanpa parameter horizontal
            st.bar_chart(rata.head(10))
    with st.container(border=True):
        html(ui.judul("Ringkasan deskriptif"))
        tertinggi, terendah = rata.index[0], rata.index[-1]
        st.markdown(f"- Jumlah provinsi dalam berkas: **{len(rata)}**; rata-rata TPT **{sd.fmt(rata.mean())}%**.\n"
                    f"- TPT tertinggi: **{tertinggi}** ({sd.fmt(rata.iloc[0])}%); terendah: **{terendah}** ({sd.fmt(rata.iloc[-1])}%).\n"
                    f"- Selisih tertinggi dan terendah: **{sd.fmt(rata.iloc[0] - rata.iloc[-1])} poin**.")
        st.caption(f"Pembanding: TPT nasional {LABEL[PERIODE[-1]]} sebesar {sd.fmt(D['ring']['tpt_terakhir'])}%. Hanya pembanding kasar; periode dan cakupan berkas Anda bisa berbeda.")



# ---------------------------------------------------------------- Dukungan Keputusan (Minggu 12)
def tab_keputusan():
    panel = D["panel"]
    html(ui.judul("Dukungan Keputusan: prioritas provinsi untuk program pilot pelatihan dan penempatan kerja",
                  "Weighted Sum Model (WSM) pada data terintegrasi. Skor membantu mengurutkan prioritas, bukan memutuskan secara otomatis."))
    html(ui.note("Label data", "Nilai kriteria berasal dari data aktual (BPS, dataset terintegrasi). Bobot adalah ASUMSI ILUSTRATIF yang ditetapkan kelompok "
                 "dan dapat Anda ubah; belum divalidasi pemangku kepentingan.", "warn"))
    tahun_pil = sorted(t for t in panel["tahun"].unique() if t > panel["tahun"].min())
    nama_ke_kode = dict(zip(panel["provinsi_nama"], panel["provinsi"]))
    with st.container(border=True):
        c1, c2 = st.columns([1, 3])
        tahun = c1.selectbox("Tahun analisis", tahun_pil, index=len(tahun_pil) - 1, key="k_thn")
        awal = [sd.nama(p) for p in kp.kandidat(panel, tahun, 5)]
        pilih = c2.multiselect("Alternatif (provinsi yang dinilai, minimal 2)", sorted(nama_ke_kode), default=awal, key=f"k_alt_{tahun}",
                               help="Bawaan: lima provinsi dengan TPT rata-rata tertinggi pada tahun analisis.")
        preset = st.selectbox("Skenario bobot", list(kp.SKENARIO), key="k_preset")
        w_awal = kp.SKENARIO[preset]
        cols = st.columns(len(kp.KODE))
        bobot = {}
        for col, k in zip(cols, kp.KODE):
            info = kp.KRITERIA[k]
            bobot[k] = col.number_input(f"{k} {info['nama']} ({info['arah']})", min_value=0, max_value=100, step=5,
                                        value=int(round(w_awal[k] * 100)), key=f"k_w_{k}_{preset}", help=info["ket"])
        total = sum(bobot.values())
        st.caption("Total bobot: 0. Isi minimal satu bobot lebih dari nol." if total == 0 else (f"Total bobot yang dimasukkan: {total}. Bobot dinormalkan otomatis agar berjumlah 100%." if total != 100 else "Total bobot: 100."))
    if len(pilih) < 2:
        st.info("Pilih minimal dua alternatif.")
        return
    X = kp.matriks(panel, [nama_ke_kode[p] for p in pilih], tahun)
    masalah = kp.periksa(X, {k: float(v) for k, v in bobot.items()}, nama=sd.nama)
    if masalah:
        for m in masalah:
            st.error(m)
        return
    b = {k: float(v) for k, v in bobot.items()}
    H = kp.hitung(X, b)
    tampil = lambda idx: [sd.nama(i) for i in idx]
    with st.container(border=True):
        html(ui.judul(f"Peringkat prioritas, {tahun}", "Skor 0–1; makin tinggi makin diprioritaskan menurut bobot yang dipilih"))
        t = pd.DataFrame({"Peringkat": H["peringkat"].values, "Provinsi": tampil(H.index), "Skor": H["skor"].round(3).values})
        a, bkol = st.columns([1, 1.3])
        a.dataframe(t, hide_index=True, use_container_width=True, column_config={"Skor": st.column_config.NumberColumn(format="%.3f"), "Peringkat": st.column_config.NumberColumn(format="%d")})
        urut = tampil(H.index)  # urutan peringkat, dipakai di kedua grafik
        dskor = pd.DataFrame({"Provinsi": urut, "Skor": H["skor"].values})
        k = kp.kontribusi(X, b).loc[H.index]
        k.index = urut
        try:
            import altair as alt
            bkol.altair_chart(alt.Chart(dskor).mark_bar(color="#0068c9").encode(
                x=alt.X("Skor:Q", scale=alt.Scale(domain=[0, 1]), title="Skor"),
                y=alt.Y("Provinsi:N", sort=urut, title=None),
                tooltip=["Provinsi", alt.Tooltip("Skor:Q", format=".3f")]).properties(height=240), use_container_width=True)
        except Exception:
            bkol.bar_chart(dskor.set_index("Provinsi"), horizontal=True)
        st.caption("Kontribusi tiap kriteria terhadap skor (w × r), urut dari peringkat 1:")
        try:
            kl = k.reset_index().rename(columns={"index": "Provinsi"}).melt("Provinsi", var_name="Kriteria", value_name="Kontribusi")
            st.altair_chart(alt.Chart(kl).mark_bar().encode(
                x=alt.X("Provinsi:N", sort=urut, title=None, axis=alt.Axis(labelAngle=0)),
                y=alt.Y("Kontribusi:Q", title="w × r"),
                color=alt.Color("Kriteria:N", scale=alt.Scale(domain=["C1", "C2", "C3", "C4"], range=["#0068c9", "#83c9ff", "#ff2b2b", "#ffabab"])),
                order=alt.Order("Kriteria:N"),
                tooltip=["Provinsi", "Kriteria", alt.Tooltip("Kontribusi:Q", format=".3f")]).properties(height=300), use_container_width=True)
        except Exception:
            st.bar_chart(k)
        besar = X[X["lonjakan_maks"] > 2]
        if len(besar):
            html(ui.note("Periksa kualitas data", "TPT " + ", ".join(sd.nama(p) for p in besar.index) + " pernah berubah lebih dari 2 poin dalam setahun pada periode 2021 sampai tahun analisis. "
                         "Perubahan sebesar ini perlu dicek (mis. perubahan cakupan wilayah atau metode) sebelum dipakai untuk keputusan; "
                         "kriteria C2 dan C4 provinsi tersebut mungkin tidak sebanding antartahun.", "warn"))
    pendek = X[X["n_tahun"] < X["n_tahun"].max()]
    if len(pendek):
        html(ui.note("Deret data lebih pendek", ", ".join(sd.nama(p) for p in pendek.index) + " hanya punya data TPT beberapa tahun (provinsi baru); "
                     "C4 dihitung dari tahun yang tersedia sehingga tidak sepenuhnya sebanding dengan provinsi lain.", "warn"))
    with st.container(border=True):
        html(ui.judul("Uji sensitivitas", "Apakah peringkat berubah bila bobot diubah?"))
        T = kp.tabel_skenario(X)
        T.index = tampil(T.index)
        T.columns = [c.split(":")[0] for c in T.columns]
        st.dataframe(T, use_container_width=True, column_config={c: st.column_config.NumberColumn(format="%d") for c in T.columns})
        r = kp.ketahanan(X, b)
        r.index = tampil(r.index)
        st.caption("Proporsi 5.000 simulasi bobot acak (di sekitar bobot yang dipilih) tempat tiap provinsi berperingkat 1:")
        st.dataframe((r * 100).rename("% simulasi peringkat 1").to_frame(), use_container_width=True, column_config={"% simulasi peringkat 1": st.column_config.NumberColumn(format="%.1f")})
        teratas = H.index[0]
        stabil = (T.loc[sd.nama(teratas)] == 1).all()
        st.markdown(f"**Bacaan:** {'Peringkat 1 stabil pada semua skenario bobot.' if stabil else 'Peringkat 1 berubah pada sebagian skenario, jadi hasil bergantung pada bobot; perlakukan sebagai arahan awal.'}")
    with st.expander("Matriks keputusan dan normalisasi (dapat ditelusuri)"):
        M = X[kp.KODE].copy(); M.index = tampil(M.index)
        M.columns = [f"{c} ({kp.KRITERIA[c]['arah']})" for c in M.columns]
        st.caption("Matriks keputusan awal X (satuan: C1, C3, C4 dalam %, C2 dalam poin persentase):")
        st.dataframe(M, use_container_width=True, column_config={c: st.column_config.NumberColumn(format="%.3f") for c in M.columns})
        R = H[kp.KODE].copy(); R.index = tampil(R.index)
        st.caption("Matriks ternormalisasi R: benefit r = x / max; cost r = min / x.")
        st.dataframe(R, use_container_width=True, column_config={c: st.column_config.NumberColumn(format="%.3f") for c in R.columns})
        st.download_button("Unduh hasil (CSV)", H.assign(provinsi=tampil(H.index)).to_csv(index=False).encode("utf-8"), f"hasil_wsm_{tahun}.csv", "text/csv")
    html(ui.note("Keterbatasan", "Hanya empat kriteria dari data yang tersedia; biaya program, kapasitas pelatihan, dan jumlah angkatan kerja belum masuk model. "
                 "Bobot bersifat subjektif. Skor menunjukkan asosiasi indikator, bukan efek program. Keputusan akhir tetap pada pengambil keputusan.", "info"))

# ---------------------------------------------------------------- Kerangka
if not st.session_state.get("user"):
    halaman_masuk()
    st.stop()
html(ui.header("Dashboard SIE-KERJA", "Prototipe proyek mahasiswa · Kelompok 4 · Sumber: BPS, Kemnaker, Karirhub",
               f"Data hingga {LABEL[PERIODE[-1]]}"))
bar_akun()
nav = st.radio("Halaman", HALAMAN, horizontal=True, key="nav", label_visibility="collapsed")
{"Ringkasan Nasional": tab_ringkasan, "Tren & Provinsi": tab_provinsi, "Pasar & Kompetitor": tab_pasar,
 "Hasil Intelijen & Rekomendasi": tab_intelijen, "Dukungan Keputusan": tab_keputusan,
 "Bandingkan Provinsi": tab_bandingkan, "Unggah & Periksa Data": tab_unggah, "Tentang & Metodologi": tab_tentang}[nav]()
st.caption("Kelompok 4 · F7A5 · Intelijen Ekonomi · Data: BPS, Kemnaker, Karirhub (statis, bukan data langsung)")
