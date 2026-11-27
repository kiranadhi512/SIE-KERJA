"""Komponen tampilan HTML/CSS untuk dashboard (tanpa Streamlit), mengikuti wireframe Minggu 9."""
from html import escape as e

NAVY, RED, ORANGE, GREEN = "#1e3a8a", "#dc2646", "#d97706", "#059669"

CSS = """<style>
.stApp{background:#f5f7fb}
.block-container{padding-top:4.5rem;max-width:1400px}
.sie-head{background:linear-gradient(90deg,#1e3a8a,#2a4a82);color:#fff;border-radius:14px;padding:18px 24px;display:flex;justify-content:space-between;align-items:center;margin-bottom:10px}
.sie-head .kicker{font-size:12px;letter-spacing:.12em;opacity:.8;font-weight:600}
.sie-head h1{font-size:24px;margin:2px 0 0;color:#fff;padding:0;line-height:1.2}
.sie-head .sub{font-size:13px;opacity:.85;margin-top:4px}
.pill{display:inline-block;padding:3px 10px;border-radius:999px;font-size:12px;font-weight:600;border:1px solid transparent}
.pill.ok{background:#d9f7ec;color:#047857;border-color:#a7ebd2}.pill.warn{background:#fef3c7;color:#92400e;border-color:#fcd34d}
.pill.red{background:#fee2e8;color:#be123c;border-color:#fecdd6}.pill.blue{background:#e0e8ff;color:#1e3a8a;border-color:#c3d2ff}
.pill.grey{background:#eef1f6;color:#475569;border-color:#d8dee8}
.kpi{background:#fff;border:1px solid #e3e8f0;border-radius:12px;padding:14px 18px;height:100%}
.kpi .l{font-size:12px;color:#64748b;letter-spacing:.05em;text-transform:uppercase}
.kpi .v{font-size:30px;font-weight:700;line-height:1.2;margin:4px 0}
.kpi .s{font-size:12.5px;color:#64748b}
.kpi .bar{height:9px;background:#e8ecf3;border-radius:6px;overflow:hidden;margin:8px 0 4px}.kpi .bar i{display:block;height:100%;background:#f59e0b}
.good{color:#059669;font-weight:600}.bad{color:#dc2646;font-weight:600}
.ptitle{font-size:14px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;color:#131b2e;margin:0}
.psub{font-size:12.5px;color:#64748b;margin:0 0 6px}
.rank{margin:7px 0}.rank .t{display:flex;justify-content:space-between;font-size:13px}
.rank .tr{height:8px;background:#edf0f6;border-radius:5px;overflow:hidden}.rank .tr i{display:block;height:100%;border-radius:5px}
.note{border-radius:12px;padding:14px 18px;margin:12px 0;font-size:13.5px}
.note.warn{background:#fffbeb;border:1px solid #fde68a;color:#78350f}
.note.info{background:#e8f0fe;border:1px solid #bfd3fb;color:#1e3a8a}
.note b.h{display:block;font-size:13px;letter-spacing:.05em;text-transform:uppercase;margin-bottom:4px}
.card-ci{background:#fffbeb;border:2px solid #fcd34d;border-radius:14px;padding:14px 18px;margin-bottom:12px;font-size:13.5px}
.card-ci .top{display:flex;justify-content:space-between;align-items:center;margin-bottom:6px}
.card-ci .top b{font-size:13px;letter-spacing:.05em;text-transform:uppercase}
.card-ci .ev{background:#fff;border:1px solid #fde68a;border-radius:10px;padding:8px 12px;margin:8px 0}
.card-ci .lim{color:#78350f;border-top:1px solid #fde68a;padding-top:6px;margin-top:6px;font-size:12.5px}
.rec{background:#f0f6ff;border:2px solid #93c5fd;border-radius:14px;padding:14px 18px}
.rec .item{background:#fff;border:1px solid #cfe0fb;border-radius:10px;padding:10px 14px;margin:8px 0;font-size:13.5px}
.rec .item .meta{display:flex;justify-content:space-between;font-size:12px;color:#475569;margin-top:6px}
table.mx{width:100%;border-collapse:collapse;font-size:13px}
table.mx th{text-align:left;font-size:11.5px;letter-spacing:.06em;text-transform:uppercase;color:#334155;padding:9px 10px;border-bottom:1px solid #dbe2ee;background:#f8fafc}
table.mx td{padding:9px 10px;border-bottom:1px solid #edf0f6;vertical-align:top}
table.mx tr.gov td{background:#f0fdf8}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:7px}
.stTabs [data-baseweb="tab-list"]{gap:4px;background:#fff;border:1px solid #e3e8f0;border-radius:12px;padding:4px 8px}
.stTabs [data-baseweb="tab"]{height:42px;border-radius:8px;padding:0 16px;font-weight:600;color:#475569}
.stTabs [aria-selected="true"]{background:#1e3a8a;color:#fff}
.stTabs [data-baseweb="tab-highlight"],.stTabs [data-baseweb="tab-border"]{display:none}
div[role="radiogroup"]{gap:6px;background:#fff;border:1px solid #e3e8f0;border-radius:12px;padding:6px 10px}
div[role="radiogroup"] label{padding:6px 14px;border-radius:8px;font-weight:600}
.stButton>button{border-radius:10px;font-weight:600}
div[data-testid="stVerticalBlockBorderWrapper"]{background:#fff;border-radius:12px}
</style>"""


def header(judul, sub, badge):
    return (f'<div class="sie-head"><div><div class="kicker">KEMNAKER · PROTOTIPE PROYEK INTELIJEN EKONOMI</div>'
            f'<h1>{e(judul)}</h1><div class="sub">{e(sub)}</div></div><div><span class="pill ok">{e(badge)}</span></div></div>')


def pill(teks, kind="grey"):
    return f'<span class="pill {kind}">{e(teks)}</span>'


def kpi(label, nilai, sub="", warna="#131b2e", delta=None, baik=None):
    d = ""
    if delta:
        d = f'<span class="{"good" if baik else "bad" if baik is False else ""}">{e(delta)}</span> '
    return f'<div class="kpi"><div class="l">{e(label)}</div><div class="v" style="color:{warna}">{e(nilai)}</div><div class="s">{d}{e(sub)}</div></div>'


def kpi_rasio(label, nilai, sub, persen, skala):
    p = max(2, min(100, persen))
    return (f'<div class="kpi"><div class="l">{e(label)}</div><div class="v" style="color:{NAVY}">{e(nilai)}</div>'
            f'<div class="bar"><i style="width:{p:.0f}%"></i></div><div class="s">{e(sub)}<br>{e(skala)}</div></div>')


def judul(teks, sub=""):
    return f'<p class="ptitle">{e(teks)}</p>' + (f'<p class="psub">{e(sub)}</p>' if sub else "")


def ranking(items, merah=2, sorot=None):
    """items: [(nama, nilai_float, teks_nilai)] terurut menurun."""
    if not items:
        return "<p class='psub'>Tidak ada data.</p>"
    mx = max(v for _, v, _ in items) or 1
    out = []
    for i, (n, v, t) in enumerate(items):
        warna = RED if i < merah else NAVY if i < 5 else "#3b82f6"
        tebal = "font-weight:700" if sorot and n == sorot else ""
        out.append(f'<div class="rank"><div class="t"><span style="{tebal}">{i + 1}. {e(n)}</span><b style="color:{warna if i < merah else "#131b2e"}">{e(t)}</b></div>'
                   f'<div class="tr"><i style="width:{100 * v / mx:.0f}%;background:{warna}"></i></div></div>')
    return "".join(out)


def note(judul_, teks, kind="warn"):
    return f'<div class="note {kind}"><b class="h">{e(judul_)}</b>{e(teks)}</div>'


def insight_box(temuan, keyakinan, sumber, update):
    kind = {"Tinggi": "warn", "Sedang": "warn", "Rendah": "red"}.get(keyakinan, "grey")
    li = "".join(f"<li>{e(t)}</li>" for t in temuan)
    return (f'<div class="note warn"><b class="h">Ringkasan Intelijen Ketenagakerjaan</b><ul style="margin:4px 0 8px 18px">{li}</ul>'
            f'{pill("Tingkat Keyakinan: " + keyakinan, kind)} {pill("Sumber: " + sumber, "grey")} '
            f'<span style="font-size:12px;color:#64748b">Data hingga {e(update)}</span><br>'
            f'<b style="color:#1e3a8a;font-size:13px">Lihat tab Hasil Intelijen &amp; Rekomendasi untuk analisis lengkap →</b></div>')


def kartu_catatan(c):
    kind = {"Tinggi": "red", "Sedang": "warn", "Rendah": "grey"}[c["keyakinan"]]
    kode = {"Tinggi": "T", "Sedang": "S", "Rendah": "R"}[c["keyakinan"]]
    return (f'<div class="card-ci"><div class="top"><b>● Catatan Intelijen #{c["id"]}</b>{pill("Keyakinan: " + c["keyakinan"] + " [" + kode + "]", kind)}</div>'
            f'<div><b>Insight:</b> {e(c["insight"])}</div>'
            f'<div class="ev"><b>Bukti:</b> {e(c["bukti"])}</div>'
            f'<div class="lim"><b>Keterbatasan:</b> {e(c["batas"])}</div></div>')


def rekomendasi(items):
    out = '<div class="rec"><p class="ptitle" style="color:#1e3a8a">Rekomendasi Pengambil Keputusan</p><p class="psub" style="color:#2563eb">Dukungan keputusan terhubung bukti dan batasan data.</p>'
    for i, x in enumerate(items, 1):
        kind = "red" if x["prioritas"] == "Tinggi" else "warn"
        dasar = ", ".join(f"Catatan #{d}" for d in x["dasar"])
        out += (f'<div class="item"><div style="display:flex;justify-content:space-between;gap:10px"><b>{i}. {e(x["teks"])}</b>{pill("Prioritas: " + x["prioritas"], kind)}</div>'
                f'<div class="meta"><span style="color:#1e3a8a">Dasar bukti: {e(dasar)}</span></div></div>')
    out += '<div class="note info" style="margin:8px 0 0"><b>Catatan transparansi:</b> setiap rekomendasi menautkan catatan intelijen dan batasan datanya; rekomendasi adalah pertimbangan analis dan perlu validasi.</div></div>'
    return out


WARNA_SKEMA = {"gratis": "ok", "n/a": "grey"}


def matriks(df):
    """df kolom: pemain, proksi_pangsa_pasar, harga_kisaran, produk_fitur, jangkauan."""
    pal = ["#2563eb", "#06b6d4", "#059669", "#0e7490", "#6366f1", "#d97706"]
    r = ('<table class="mx"><tr><th>Platform</th><th>Jenis layanan</th><th>Skema harga</th><th>Proksi kunjungan</th><th>Jangkauan</th></tr>')
    for i, x in enumerate(df.itertuples()):
        gov = "gov" if "Karirhub" in x.pemain else ""
        tag = ' ' + pill("Portal resmi", "ok") if gov else ""
        r += (f'<tr class="{gov}"><td><span class="dot" style="background:{pal[i % len(pal)]}"></span><b>{e(x.pemain)}</b>{tag}</td>'
              f'<td>{e(x.produk_fitur)}</td><td>{e(x.harga_kisaran)}</td><td>{e(x.proksi_pangsa_pasar)}</td><td>{e(x.jangkauan)}</td></tr>')
    return r + "</table>"
