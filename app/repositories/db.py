"""Connection setup and SQL access. Commit boundaries live in services."""
import sqlite3
from flask import current_app, g


def connect(path, timeout=3000):
    db = sqlite3.connect(path, isolation_level=None, timeout=timeout / 1000)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    db.execute('PRAGMA journal_mode=WAL')
    db.execute(f'PRAGMA busy_timeout={int(timeout)}')
    return db


def get_db():
    if 'db' not in g:
        g.db = connect(current_app.config['DATABASE'], current_app.config['DB_TIMEOUT_MS'])
    return g.db


def close_db(error=None):
    db = g.pop('db', None)
    if db:
        db.close()


def one(sql, params=()):
    return get_db().execute(sql, params).fetchone()


def all_rows(sql, params=()):
    return get_db().execute(sql, params).fetchall()


def execute(sql, params=()):
    return get_db().execute(sql, params)
