from datetime import datetime
from conftest import client_for,book,execute,post


def test_ST_2_2_AC1_only_own_and_fields(env):
    app,_=env;a,b=client_for(app),client_for(app,3)
    rid=book(a).json['id'];book(b)
    records=a.get('/reservations').json['items']
    assert len(records)==1 and records[0]['id']==rid
    assert {'name','quantity','business_date','slot_code','status','reservation_no'}<=records[0].keys()


def test_ST_2_2_AC2_other_user_detail(env):
    app,_=env;a,b=client_for(app),client_for(app,3)
    rid=book(b).json['id']
    assert a.get(f'/reservations/{rid}').status_code==404


def test_ST_2_2_AC3_stable_pagination(env):
    app,_=env;c=client_for(app)
    # Historical cancelled records do not consume capacity.
    for i in range(21):
        execute(app,"INSERT INTO reservations(reservation_no,user_id,slot_id,quantity,status,created_at) VALUES(?,2,1,1,'cancelled',?)",(f'HIST-{i}','2026-12-05T00:00:00.000000+00:00'))
    first=c.get('/reservations').json;second=c.get('/reservations?page=2').json
    assert len(first['items'])==20 and len(second['items'])==1
    ids=[r['id'] for r in first['items']+second['items']]
    assert len(set(ids))==21 and ids==sorted(ids,reverse=True)


def test_ST_2_2_AC4_expired_read_and_overdue(env):
    app,moment=env;a,b,admin=client_for(app),client_for(app,3),client_for(app,1)
    rid=book(a).json['id'];rid2=book(b).json['id']
    moment[0]=datetime.fromisoformat('2026-12-06T08:00:00+08:00');post(admin,f'/admin/reservations/{rid2}/checkout')
    moment[0]=datetime.fromisoformat('2026-12-06T10:00:00+08:00')
    assert a.get(f'/reservations/{rid}').json['status']=='no_show'
    record=b.get(f'/reservations/{rid2}').json
    assert record['status']=='checked_out' and record['overdue']
