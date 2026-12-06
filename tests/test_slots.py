from datetime import datetime,timedelta
from conftest import client_for,execute,book,post


def test_ST_1_3_AC1_date_window_and_missing_slots(env):
    app,_=env;c=client_for(app)
    assert c.get('/equipment/1/slots?date=2026-12-06').status_code==200
    rows=c.get('/equipment/1/slots?date=2026-12-12').json['items']
    assert len(rows)==3 and all(r['slot_id'] is None and not r['bookable'] for r in rows)
    assert c.get('/equipment/1/slots?date=2026-12-13').status_code==400
    assert c.get('/equipment/1/slots?date=2026-12-05').status_code==400


def test_ST_1_3_AC2_capacity_and_returned_accounting(env):
    app,moment=env;c=client_for(app);a=client_for(app,1)
    rid=book(c,q=2).json['id']
    assert c.get('/equipment/1/slots').json['items'][0]['available']==3
    moment[0]=datetime.fromisoformat('2026-12-06T08:00:00+08:00')
    assert post(a,f'/admin/reservations/{rid}/checkout').status_code==200
    assert post(a,f'/admin/reservations/{rid}/return').status_code==200
    row=c.get('/equipment/1/slots').json['items'][0]
    assert row['available']==3 and row['reserved_quantity']==2


def test_ST_1_3_AC3_start_and_closed(env):
    app,moment=env;c=client_for(app)
    execute(app,'UPDATE slot_inventory SET is_open=0 WHERE id=1')
    assert not c.get('/equipment/1/slots').json['items'][0]['bookable']
    execute(app,'UPDATE slot_inventory SET is_open=1 WHERE id=1')
    moment[0]=datetime.fromisoformat('2026-12-06T08:00:00+08:00')
    assert not c.get('/equipment/1/slots').json['items'][0]['bookable']


def test_ST_1_3_AC4_bad_date_and_timezone(env):
    app,_=env;c=client_for(app)
    for value in ['bad','2026-02-30','20261206']:
        assert c.get('/equipment/1/slots?date='+value).status_code==400
    r=c.get('/equipment/1/slots').json['items'][0]
    assert r['start_at'].startswith('2026-12-06T00:00:00') and r['start_at'].endswith('+00:00')
    html=c.get('/equipment/1',headers={'Accept':'text/html'}).get_data(as_text=True)
    assert '08:00—10:00' in html and 'Asia/Shanghai' in html
