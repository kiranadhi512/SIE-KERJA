"""Akun pengguna (sign up / sign in) untuk prototipe. Hanya pustaka standar Python.
Penyimpanan: SQLite di db/auth.sqlite (dibuat otomatis). Sandi disimpan sebagai hash scrypt + garam acak, tidak pernah polos.
Catatan: ini untuk demo kelas, bukan sistem produksi (tanpa verifikasi email, tanpa 'lupa sandi')."""
import hashlib
import hmac
import os
import re
import secrets
import sqlite3
from pathlib import Path

DB = Path(os.environ.get("SIE_AUTH_DB", Path(__file__).parent / "db" / "auth.sqlite"))
PERAN = ["Pencari kerja", "Mahasiswa / peneliti", "Pemda / analis"]
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _db():
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT UNIQUE NOT NULL, nama TEXT NOT NULL, peran TEXT NOT NULL,
        garam TEXT NOT NULL, hash TEXT NOT NULL, provinsi_favorit TEXT, dibuat TEXT DEFAULT CURRENT_TIMESTAMP)""")
    return c


def _hash(sandi, garam):
    return hashlib.scrypt(sandi.encode("utf-8"), salt=bytes.fromhex(garam), n=2 ** 14, r=8, p=1).hex()


def daftar(email, nama, sandi, sandi2, peran):
    """Kembalikan (ok, pesan)."""
    email = (email or "").strip().lower()
    nama = (nama or "").strip()
    if not nama:
        return False, "Nama wajib diisi."
    if not EMAIL.match(email):
        return False, "Format email tidak valid."
    if peran not in PERAN:
        return False, "Pilih peran."
    if len(sandi or "") < 8:
        return False, "Sandi minimal 8 karakter."
    if sandi != sandi2:
        return False, "Konfirmasi sandi tidak sama."
    garam = secrets.token_hex(16)
    try:
        with _db() as c:
            c.execute("INSERT INTO users(email,nama,peran,garam,hash) VALUES (?,?,?,?,?)", (email, nama, peran, garam, _hash(sandi, garam)))
    except sqlite3.IntegrityError:
        return False, "Email sudah terdaftar."
    return True, "Akun dibuat. Silakan masuk."


def masuk(email, sandi):
    """Kembalikan dict pengguna (tanpa hash) atau None."""
    email = (email or "").strip().lower()
    with _db() as c:
        r = c.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
    if r is None:
        _hash(sandi or "", secrets.token_hex(16))  # waktu tanggap relatif sama
        return None
    if not hmac.compare_digest(_hash(sandi or "", r["garam"]), r["hash"]):
        return None
    return {k: r[k] for k in ("id", "email", "nama", "peran", "provinsi_favorit")}


def simpan_favorit(user_id, provinsi):
    with _db() as c:
        c.execute("UPDATE users SET provinsi_favorit=? WHERE id=?", (provinsi, user_id))


def tambah_umpan_balik(user_id, halaman, jenis, pesan):
    pesan = (pesan or "").strip()
    if len(pesan) < 5:
        return False, "Tulis pesan minimal 5 karakter."
    with _db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS umpan_balik (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, halaman TEXT,
                     jenis TEXT, pesan TEXT, dibuat TEXT DEFAULT CURRENT_TIMESTAMP)""")
        c.execute("INSERT INTO umpan_balik(user_id,halaman,jenis,pesan) VALUES (?,?,?,?)", (user_id, halaman, jenis, pesan[:1000]))
    return True, "Terima kasih, laporan tersimpan."


def umpan_balik_saya(user_id):
    with _db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS umpan_balik (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, halaman TEXT,
                     jenis TEXT, pesan TEXT, dibuat TEXT DEFAULT CURRENT_TIMESTAMP)""")
        return [dict(r) for r in c.execute("SELECT halaman,jenis,pesan,dibuat FROM umpan_balik WHERE user_id=? ORDER BY id DESC", (user_id,))]


def hapus_akun(user_id):
    with _db() as c:
        c.execute("DELETE FROM users WHERE id=?", (user_id,))
        try:
            c.execute("DELETE FROM umpan_balik WHERE user_id=?", (user_id,))
        except sqlite3.OperationalError:
            pass
