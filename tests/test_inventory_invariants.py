from datetime import datetime
import sqlite3
import pytest
from conftest import client_for,book,post,execute


def assert_invariants(app):
    from app.repositories.db import get_db
    with app.app_context():
        db=get_db()
        assert not db.execute("SELECT s.id FROM slot_inventory s LEFT JOIN reservations r ON r.slot_id=s.id GROUP BY s.id HAVING s.reserved_quantity != COALESCE(SUM(CASE WHEN r.status IN ('confirmed','checked_out','returned') THEN r.quantity ELSE 0 END),0)").fetchall()
        assert not db.execute("SELECT e.id FROM equipment e LEFT JOIN slot_inventory s ON s.equipment_id=e.id LEFT JOIN reservations r ON r.slot_id=s.id GROUP BY e.id HAVING e.checked_out_quantity != COALESCE(SUM(CASE WHEN r.status='checked_out' THEN r.quantity ELSE 0 END),0)").fetchall()
        assert not db.execute('PRAGMA foreign_key_check').fetchall()


def test_inventory_invariants_through_full_lifecycle(env):
    app,moment=env;a,b,admin=client_for(app),client_for(app,3),client_for(app,1)
    first=book(a,q=2).json['id'];second=book(b).json['id'];assert_invariants(app)
    post(b,f'/reservations/{second}/cancel');assert_invariants(app)
    moment[0]=datetime.fromisoformat('2026-12-06T08:00:00+08:00');post(admin,f'/admin/reservations/{first}/checkout');assert_invariants(app)
    post(admin,f'/admin/reservations/{first}/return');assert_invariants(app)
    moment[0]=datetime.fromisoformat('2026-12-06T10:00:00+08:00');a.get('/reservations');assert_invariants(app)


def test_db_constraints_cannot_store_negative_stock(env):
    app,_=env
    with pytest.raises(sqlite3.IntegrityError):execute(app,'UPDATE slot_inventory SET reserved_quantity=-1 WHERE id=1')
    with pytest.raises(sqlite3.IntegrityError):execute(app,'UPDATE equipment SET checked_out_quantity=6 WHERE id=1')
