import sqlite3
from functools import wraps
from app.repositories.db import get_db
from app.errors import DomainError


def atomic(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        db = get_db()
        for attempt in range(2):
            try:
                db.execute('BEGIN IMMEDIATE')
                result = fn(*args, **kwargs)
                db.commit()
                return result
            except sqlite3.OperationalError as exc:
                db.rollback()
                if 'locked' in str(exc).lower() or 'busy' in str(exc).lower():
                    if attempt == 0:
                        continue
                    raise DomainError('DATABASE_BUSY', '系统繁忙，请稍后重试', 503) from exc
                raise
            except Exception:
                db.rollback()
                raise
    return wrapped
