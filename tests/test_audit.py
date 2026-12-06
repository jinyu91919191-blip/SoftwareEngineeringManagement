from datetime import datetime
import sqlite3
import pytest
from conftest import client_for,book,post,row,execute


@pytest.mark.parametrize('action',['create','cancel','checkout','return','equipment','slot','expire'])
def test_NFR05_audit_failure_rolls_back_business(env,action):
    app,moment=env;c,a=client_for(app),client_for(app,1)
    rid=None
    if action not in ('create','equipment','slot'):
        rid=book(c,q=2).json['id']
    if action in ('checkout','return'):
        moment[0]=datetime.fromisoformat('2026-12-06T08:00:00+08:00')
    if action=='return':post(a,f'/admin/reservations/{rid}/checkout')
    before={table:row(app,f'SELECT * FROM {table} ORDER BY id LIMIT 1') for table in ['equipment','slot_inventory','reservations']}
    audit_count=row(app,'SELECT COUNT(*) n FROM audit_events')['n']
    execute(app,"CREATE TRIGGER audit_fault BEFORE INSERT ON audit_events BEGIN SELECT RAISE(ABORT,'injected-audit-failure'); END")
    with pytest.raises(sqlite3.IntegrityError):
        if action=='create':book(c)
        elif action in ('cancel','checkout','return'):
            path=f'/reservations/{rid}/cancel' if action=='cancel' else f'/admin/reservations/{rid}/{action}'
            post(c if action=='cancel' else a,path)
        elif action=='equipment':post(a,'/admin/equipment/1',{'name':'修改后'},method='PATCH')
        elif action=='slot':post(a,'/admin/equipment/1/slots/2026-12-06/S1',{'capacity':4,'is_open':False},method='PUT')
        else:
            moment[0]=datetime.fromisoformat('2026-12-06T10:00:00+08:00');c.get('/reservations')
    for table in before:assert row(app,f'SELECT * FROM {table} ORDER BY id LIMIT 1')==before[table]
    assert row(app,'SELECT COUNT(*) n FROM audit_events')['n']==audit_count


def test_audit_has_actor_request_and_no_secret(env):
    app,_=env;c=client_for(app);rid=book(c).json['id'];post(c,f'/reservations/{rid}/cancel')
    event=row(app,"SELECT * FROM audit_events WHERE action='reservation.cancel'")
    assert event['actor_user_id']==2 and event['request_id'] and event['occurred_at'].endswith('+00:00')
    assert 'password' not in event['after_json'] and 'csrf' not in event['after_json']
