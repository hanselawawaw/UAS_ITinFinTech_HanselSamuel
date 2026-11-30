"""Akses SQLite. Sengaja TIDAK menyimpan isi pesan pengguna (minimisasi data, UU PDP)."""
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from i18n import PesanError

DEFAULT_DB = Path(__file__).resolve().parent / "data" / "app.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    pw_hash TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS analyses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id),
    created_at TEXT NOT NULL,
    nama_pinjol TEXT,
    skor INTEGER NOT NULL,
    tingkat TEXT NOT NULL,
    ringkasan TEXT NOT NULL
);
"""


@contextmanager
def connect(path):
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def init_db(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with connect(path) as c:
        c.executescript(SCHEMA)


def buat_user(path, username, pw_hash):
    try:
        with connect(path) as c:
            cur = c.execute("INSERT INTO users (username, pw_hash, created_at) VALUES (?, ?, ?)",
                            (username, pw_hash, _now()))
            return cur.lastrowid
    except sqlite3.IntegrityError:
        raise PesanError("err.username_taken")


def user_by_name(path, username):
    with connect(path) as c:
        return c.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()


def user_by_id(path, user_id):
    with connect(path) as c:
        return c.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def simpan_analisis(path, user_id, nama_pinjol, skor, tingkat, ringkasan):
    with connect(path) as c:
        c.execute("INSERT INTO analyses (user_id, created_at, nama_pinjol, skor, tingkat, ringkasan) "
                  "VALUES (?, ?, ?, ?, ?, ?)",
                  (user_id, _now(), nama_pinjol or None, skor, tingkat, ringkasan))


def daftar_analisis(path, user_id, limit=50):
    with connect(path) as c:
        return c.execute("SELECT * FROM analyses WHERE user_id = ? ORDER BY id DESC LIMIT ?",
                         (user_id, limit)).fetchall()
