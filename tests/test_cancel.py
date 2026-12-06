from datetime import datetime
import pytest
from conftest import client_for,book,post,row


def test_ST_2_3_AC1_cancel_one_second_before_start(env):
    app,moment=env;c=client_for(app);rid=book(c,q=2).json['id']
    moment[0]=datetime.fromisoformat('2026-12-06T07:59:59+08:00')
    assert post(c,f'/reservations/{rid}/cancel').json['status']=='cancelled'
    assert row(app,'SELECT reserved_quantity FROM slot_inventory')['reserved_quantity']==0
    assert row(app,"SELECT COUNT(*) n FROM audit_events WHERE action='reservation.cancel'")['n']==1


def test_ST_2_3_AC2_repeated_cancel(env):
    app,_=env;c=client_for(app);rid=book(c).json['id']
    for i in range(4):assert post(c,f'/reservations/{rid}/cancel').status_code==200
    assert row(app,'SELECT reserved_quantity FROM slot_inventory')['reserved_quantity']==0
    assert row(app,"SELECT COUNT(*) n FROM audit_events WHERE action='reservation.cancel'")['n']==1


@pytest.mark.parametrize('time',['2026-12-06T08:00:00+08:00','2026-12-06T10:00:00+08:00'])
def test_ST_2_3_AC3_cancel_too_late(env,time):
    app,moment=env;c=client_for(app);rid=book(c).json['id']
    moment[0]=datetime.fromisoformat(time)
    assert post(c,f'/reservations/{rid}/cancel').status_code==409
