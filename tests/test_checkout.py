from datetime import datetime
import pytest
from conftest import client_for,book,post,row


def test_ST_3_3_AC1_at_start_checkout(env):
    app,moment=env;c,a=client_for(app),client_for(app,1);rid=book(c,q=2).json['id']
    moment[0]=datetime.fromisoformat('2026-12-06T08:00:00+08:00')
    r=post(a,f'/admin/reservations/{rid}/checkout')
    assert r.status_code==200 and r.json['status']=='checked_out' and r.json['checked_out_at']
    assert row(app,'SELECT checked_out_quantity FROM equipment')['checked_out_quantity']==2
    assert row(app,'SELECT reserved_quantity FROM slot_inventory')['reserved_quantity']==2


def test_ST_3_3_AC2_repeated_checkout(env):
    app,moment=env;c,a=client_for(app),client_for(app,1);rid=book(c).json['id']
    moment[0]=datetime.fromisoformat('2026-12-06T08:00:00+08:00')
    for i in range(3):assert post(a,f'/admin/reservations/{rid}/checkout').status_code==200
    assert row(app,'SELECT checked_out_quantity FROM equipment')['checked_out_quantity']==1
    assert row(app,"SELECT COUNT(*) n FROM audit_events WHERE action='reservation.checkout'")['n']==1


@pytest.mark.parametrize('at',['2026-12-06T07:59:59+08:00','2026-12-06T10:00:00+08:00'])
def test_ST_3_3_AC4_pickup_window(env,at):
    app,moment=env;c,a=client_for(app),client_for(app,1);rid=book(c).json['id']
    moment[0]=datetime.fromisoformat(at)
    assert post(a,f'/admin/reservations/{rid}/checkout').status_code==409
    assert row(app,'SELECT checked_out_quantity FROM equipment')['checked_out_quantity']==0
