from datetime import datetime
from conftest import client_for,book,post,execute


def test_ST_3_2_AC1_combined_filter(env):
    app,_=env;a=client_for(app,1);c=client_for(app);book(c);book(client_for(app,3))
    r=a.get('/admin/reservations?date=2026-12-06&status=confirmed&equipment_id=1&student_no=20260001')
    assert r.status_code==200 and r.json['total']==1
    assert r.json['items'][0]['student_no']=='20260001'
    assert a.get('/admin/reservations?student_no=unknown').json['total']==0


def test_ST_3_2_AC2_pagination(env):
    app,_=env;a=client_for(app,1)
    for i in range(23):
        execute(app,"INSERT INTO reservations(reservation_no,user_id,slot_id,quantity,status,created_at) VALUES(?,2,1,1,'cancelled','2026-12-05T00:00:00+00:00')",(f'admin-hist-{i}',))
    x=a.get('/admin/reservations').json;y=a.get('/admin/reservations?page=2').json
    assert len(x['items'])==20 and len(y['items'])==3
    assert len({r['id'] for r in x['items']+y['items']})==23
    assert a.get('/admin/reservations?per_page=1000').json['per_page']==100


def test_ST_3_2_AC3_forbidden(env):
    app,_=env
    assert client_for(app).get('/admin/reservations').status_code==403


def test_ST_3_2_AC4_expire_before_filter(env):
    app,moment=env;a=client_for(app,1);book(client_for(app))
    moment[0]=datetime.fromisoformat('2026-12-06T10:00:00+08:00')
    assert a.get('/admin/reservations?status=confirmed').json['total']==0
    assert a.get('/admin/reservations?status=no_show').json['total']==1
    assert a.get('/admin/reservations?date=bad').status_code==400
    assert a.get('/admin/reservations?equipment_id=bad').status_code==400
    assert a.get('/admin/reservations?status=bad').status_code==400
