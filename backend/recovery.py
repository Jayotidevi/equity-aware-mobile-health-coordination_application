"""Verified SQLite snapshot backup and recovery to a NEW destination only."""
from pathlib import Path
from contextlib import closing
import os
import sqlite3
import tempfile
from .database import connection

def _check(c):
    if c.execute('PRAGMA integrity_check').fetchone()[0]!='ok' or c.execute('PRAGMA foreign_key_check').fetchall():
        raise RuntimeError('Database integrity check failed')
    if c.execute('PRAGMA user_version').fetchone()[0]!=1:
        raise RuntimeError('Unsupported schema version')

def backup(source, destination):
    destination=Path(destination).resolve()
    if destination.exists() or any(Path(str(destination)+s).exists() for s in ('-wal','-shm','-journal')):
        raise FileExistsError(destination)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        staging=Path(temp)/'snapshot.sqlite3'
        with connection(source,readonly=True) as src, closing(sqlite3.connect(staging)) as dst:
            src.backup(dst)
            dst.execute('PRAGMA journal_mode=WAL')
            _check(dst)
            dst.execute('PRAGMA wal_checkpoint(TRUNCATE)')
        with connection(staging,readonly=True) as verify:
            _check(verify)
        os.link(staging,destination)
    return destination

def recover(snapshot,destination):
    return backup(snapshot,destination)
