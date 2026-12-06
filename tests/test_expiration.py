from datetime import datetime
from conftest import client_for,book,post,row


def test_ST_2_4_AC1_end_marks_no_show_and_releases(env):
    app,moment=env;c=client_for(app);rid=book(c,q=2).json['id']
    moment[0]=datetime.fromisoformat('2026-12-06T09:59:59+08:00')
    assert c.get(f'/reservations/{rid}').json['status']=='confirmed'
    moment[0]=datetime.fromisoformat('2026-12-06T10:00:00+08:00')
    assert c.get(f'/reservations/{rid}').json['status']=='no_show'
    assert row(app,'SELECT reserved_quantity FROM slot_inventory')['reserved_quantity']==0
    assert row(app,"SELECT actor_user_id FROM audit_events WHERE action='reservation.expire'")['actor_user_id'] is None


def test_ST_2_4_AC2_expiration_idempotent(env):
    app,moment=env;c=client_for(app);book(c)
    moment[0]=datetime.fromisoformat('2026-12-06T10:00:00+08:00')
    for i in range(5):assert c.get('/reservations').status_code==200
    assert row(app,"SELECT COUNT(*) n FROM audit_events WHERE action='reservation.expire'")['n']==1


def test_ST_2_4_AC3_overdue_never_auto_returns(env):
    app,moment=env;c,a=client_for(app),client_for(app,1);rid=book(c).json['id']
    moment[0]=datetime.fromisoformat('2026-12-06T08:00:00+08:00');post(a,f'/admin/reservations/{rid}/checkout')
    moment[0]=datetime.fromisoformat('2026-12-07T10:00:00+08:00')
    r=c.get(f'/reservations/{rid}').json
    assert r['overdue'] and r['status']=='checked_out'
    assert row(app,'SELECT checked_out_quantity FROM equipment')['checked_out_quantity']==1


def test_ST_2_4_AC4_terminal_states_unchanged(env):
    app,moment=env;c=client_for(app);rid=book(c).json['id'];post(c,f'/reservations/{rid}/cancel')
    moment[0]=datetime.fromisoformat('2026-12-07T10:00:00+08:00')
    assert c.get(f'/reservations/{rid}').json['status']=='cancelled'
    assert row(app,"SELECT COUNT(*) n FROM audit_events WHERE action='reservation.expire'")['n']==0
