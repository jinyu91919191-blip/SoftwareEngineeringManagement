from datetime import datetime
from conftest import client_for,book,post,row


def test_ST_3_4_AC1_return_overdue_and_preserve_quota(env):
    app,moment=env;c,a=client_for(app),client_for(app,1);rid=book(c,q=2).json['id']
    moment[0]=datetime.fromisoformat('2026-12-06T08:00:00+08:00');post(a,f'/admin/reservations/{rid}/checkout')
    moment[0]=datetime.fromisoformat('2026-12-07T10:00:00+08:00')
    result=post(a,f'/admin/reservations/{rid}/return')
    assert result.status_code==200 and result.json['status']=='returned' and result.json['returned_at']
    assert row(app,'SELECT checked_out_quantity FROM equipment')['checked_out_quantity']==0
    assert row(app,'SELECT reserved_quantity FROM slot_inventory')['reserved_quantity']==2


def test_ST_3_4_AC2_repeat_return(env):
    app,moment=env;c,a=client_for(app),client_for(app,1);rid=book(c).json['id']
    moment[0]=datetime.fromisoformat('2026-12-06T08:00:00+08:00');post(a,f'/admin/reservations/{rid}/checkout')
    for i in range(3):assert post(a,f'/admin/reservations/{rid}/return').status_code==200
    assert row(app,'SELECT checked_out_quantity FROM equipment')['checked_out_quantity']==0
    assert row(app,"SELECT COUNT(*) n FROM audit_events WHERE action='reservation.return'")['n']==1


def test_ST_3_4_AC3_wrong_state_or_role(env):
    app,_=env;c,a=client_for(app),client_for(app,1);rid=book(c).json['id']
    assert post(a,f'/admin/reservations/{rid}/return').status_code==409
    assert post(c,f'/admin/reservations/{rid}/return').status_code==403
    post(c,f'/reservations/{rid}/cancel')
    assert post(a,f'/admin/reservations/{rid}/return').status_code==409
