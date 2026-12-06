from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from threading import Barrier
import pytest
from conftest import client_for,book,post,row,execute,evidence


@pytest.mark.parametrize('round_no',range(1,11))
def test_ST_1_4_AC3_stock_race_20_students(env,round_no):
    app,_=env
    execute(app,'UPDATE slot_inventory SET capacity=1 WHERE id=1')
    barrier=Barrier(20)
    def worker(uid):
        c=client_for(app,uid);barrier.wait(timeout=10)
        r=book(c,key=f'concurrency-key-{uid:08}')
        return {'uid':uid,'status':r.status_code,'code':r.json.get('error',{}).get('code')}
    with ThreadPoolExecutor(max_workers=20) as pool:
        responses=list(pool.map(worker,range(2,22)))
    stock=row(app,'SELECT * FROM slot_inventory WHERE id=1')
    count=row(app,'SELECT COUNT(*) n FROM reservations')['n']
    evidence(f'concurrency_booking_round_{round_no:02}.json',{'round':round_no,'workers':20,'real_file_database':True,'responses':responses,'stock':stock,'reservations':count})
    assert Counter(r['status'] for r in responses)=={201:1,409:19}
    assert all(r['code']=='INSUFFICIENT_CAPACITY' for r in responses if r['status']==409)
    assert stock['reserved_quantity']==1 and count==1
    assert row(app,'SELECT COUNT(*) n FROM idempotency_requests')['n']==1


@pytest.mark.parametrize('round_no',range(1,11))
def test_ST_3_3_AC3_physical_last_item_race(env,round_no):
    app,moment=env
    first=book(client_for(app,2)).json['id'];second=book(client_for(app,3)).json['id']
    # An overdue previous-day checkout consumes four of five physical items.
    execute(app,"INSERT INTO slot_inventory(id,equipment_id,business_date,slot_code,start_at,end_at,capacity,reserved_quantity) VALUES(2,1,'2026-12-05','S3','2026-12-05T06:00:00.000000+00:00','2026-12-05T08:00:00.000000+00:00',5,4)")
    for uid in (4,5):
        execute(app,"INSERT INTO reservations(reservation_no,user_id,slot_id,quantity,status,created_at) VALUES(?,?,2,2,'checked_out','2026-12-05T05:00:00.000000+00:00')",(f'overdue-{uid}',uid))
    execute(app,'UPDATE equipment SET checked_out_quantity=4 WHERE id=1')
    moment[0]=datetime.fromisoformat('2026-12-06T08:00:00+08:00')
    barrier=Barrier(2)
    def worker(rid):
        c=client_for(app,1);barrier.wait(timeout=10)
        response=post(c,f'/admin/reservations/{rid}/checkout')
        return {'reservation_id':rid,'status':response.status_code,'code':response.json.get('error',{}).get('code')}
    with ThreadPoolExecutor(max_workers=2) as pool:responses=list(pool.map(worker,[first,second]))
    stock=row(app,'SELECT * FROM equipment WHERE id=1')
    evidence(f'concurrency_checkout_round_{round_no:02}.json',{'round':round_no,'responses':responses,'equipment':stock})
    assert sorted(r['status'] for r in responses)==[200,409]
    assert next(r for r in responses if r['status']==409)['code']=='INSUFFICIENT_PHYSICAL'
    assert stock['checked_out_quantity']==5
    assert row(app,"SELECT COUNT(*) n FROM reservations WHERE slot_id=1 AND status='checked_out'")['n']==1


@pytest.mark.parametrize('action',['cancel','return','expire'])
def test_concurrent_repeated_transition_only_counts_once(env,action):
    app,moment=env;c=client_for(app);rid=book(c).json['id']
    if action=='return':
        moment[0]=datetime.fromisoformat('2026-12-06T08:00:00+08:00');post(client_for(app,1),f'/admin/reservations/{rid}/checkout')
    if action=='expire':moment[0]=datetime.fromisoformat('2026-12-06T10:00:00+08:00')
    barrier=Barrier(4)
    def worker(_):
        c=client_for(app,1 if action=='return' else 2);barrier.wait(timeout=10)
        return (c.get('/reservations') if action=='expire' else post(c,f'/reservations/{rid}/cancel' if action=='cancel' else f'/admin/reservations/{rid}/return')).status_code
    with ThreadPoolExecutor(max_workers=4) as pool:assert list(pool.map(worker,range(4)))==[200]*4
    assert row(app,'SELECT checked_out_quantity FROM equipment')['checked_out_quantity']==0
    assert row(app,'SELECT reserved_quantity FROM slot_inventory')['reserved_quantity']==(1 if action=='return' else 0)


def test_database_busy_returns_503_without_writes(env):
    from app.repositories.db import connect
    app,_=env;app.config['DB_TIMEOUT_MS']=10
    db=connect(app.config['DATABASE']);db.execute('BEGIN IMMEDIATE')
    try:
        result=book(client_for(app))
        assert result.status_code==503 and result.json['error']['code']=='DATABASE_BUSY'
    finally:db.rollback();db.close()
    assert row(app,'SELECT COUNT(*) n FROM reservations')['n']==0
