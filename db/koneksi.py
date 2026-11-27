"""Koneksi database untuk pemuat dan aplikasi. SIE_SUMBER: csv (bawaan) | mysql | sqlite."""
import os
from pathlib import Path


def sumber():
    return os.environ.get("SIE_SUMBER", "csv").lower()


def sqlite_path():
    return os.environ.get("SIE_SQLITE", str(Path(__file__).parent / "sie.sqlite"))


def placeholder():
    return "?" if sumber() == "sqlite" else "%s"


def connect(with_db=True):
    if sumber() == "sqlite":
        import sqlite3
        return sqlite3.connect(sqlite_path())
    import pymysql
    return pymysql.connect(
        host=os.environ.get("SIE_DB_HOST", "localhost"), port=int(os.environ.get("SIE_DB_PORT", "3306")),
        user=os.environ.get("SIE_DB_USER", "root"), password=os.environ.get("SIE_DB_PASSWORD", ""),
        database=os.environ.get("SIE_DB_NAME", "sie") if with_db else None, charset="utf8mb4")
