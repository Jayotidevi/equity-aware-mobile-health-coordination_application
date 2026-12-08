"""SQLite connection and explicit write transaction management."""
from contextlib import contextmanager
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
DATABASE = ROOT / 'db/runtime/mobile_health.sqlite3'

@contextmanager
def connection(path=DATABASE, *, readonly=False):
    path = Path(path).resolve(strict=True)
    conn = sqlite3.connect(path.as_uri() + ('?mode=ro' if readonly else '?mode=rw'), uri=True, isolation_level=None, timeout=5)
    try:
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA foreign_keys=ON')
        conn.execute('PRAGMA recursive_triggers=ON')
        conn.execute('PRAGMA busy_timeout=5000')
        if not readonly:
            conn.execute('PRAGMA synchronous=FULL')
            if conn.execute('PRAGMA journal_mode').fetchone()[0].lower() != 'wal':
                raise RuntimeError('Runtime database must use WAL')
        yield conn
    finally:
        conn.close()

@contextmanager
def transaction(path=DATABASE):
    with connection(path) as conn:
        conn.execute('BEGIN IMMEDIATE')
        try:
            yield conn
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
