import pytest
import sqlite3
from conftest import client_for,book,post,row,execute


def test_ST_1_4_AC1_idempotency_ten_replays(env):
    app,_=env;c=client_for(app)
    first=book(c); assert first.status_code==201
    for i in range(10):
        r=book(c); assert r.status_code==200 and r.json['id']==first.json['id']
    assert row(app,'SELECT COUNT(*) n FROM reservations')['n']==1
    assert row(app,'SELECT reserved_quantity FROM slot_inventory WHERE id=1')['reserved_quantity']==1


def test_ST_1_4_AC2_key_and_active_unique_conflicts(env):
    app,_=env;c=client_for(app)
    assert book(c).status_code==201
    assert book(c,q=2).json['error']['code']=='IDEMPOTENCY_CONFLICT'
    assert book(c,key='another-request-key-123').json['error']['code']=='DUPLICATE_RESERVATION'
    with app.app_context():
        from app.repositories.db import get_db
        with pytest.raises(sqlite3.IntegrityError):
            get_db().execute("INSERT INTO reservations(reservation_no,user_id,slot_id,quantity,status,created_at) VALUES('duplicate',2,1,1,'confirmed','2026-12-06T00:00:00+00:00')")


@pytest.mark.parametrize('q',[0,3,1.5,True,-1,None,'1'])
def test_ST_1_4_AC4_invalid_quantity(env,q):
    app,_=env;c=client_for(app)
    assert book(c,q=q).status_code==400
    assert row(app,'SELECT COUNT(*) n FROM reservations')['n']==0
    assert row(app,'SELECT reserved_quantity FROM slot_inventory')['reserved_quantity']==0


def test_ST_1_4_AC4_insert_failure_rolls_back(env):
    app,_=env;c=client_for(app)
    execute(app,"CREATE TRIGGER fail_insert BEFORE INSERT ON reservations BEGIN SELECT RAISE(ABORT,'injected'); END")
    assert book(c).status_code==409
    assert row(app,'SELECT reserved_quantity FROM slot_inventory')['reserved_quantity']==0
    assert row(app,'SELECT COUNT(*) n FROM idempotency_requests')['n']==0


@pytest.mark.parametrize('key',[None,'short','中'*16,'x'*129,' '*16])
def test_invalid_key(env,key):
    app,_=env
    assert book(client_for(app),key=key).status_code==400


def test_key_replay_after_cancel_does_not_rebook(env):
    app,_=env;c=client_for(app)
    rid=book(c).json['id'];post(c,f'/reservations/{rid}/cancel')
    replay=book(c)
    assert replay.status_code==200 and replay.json['status']=='cancelled'
    assert book(c,key='new-intent-after-cancel').status_code==201
