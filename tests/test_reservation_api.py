from datetime import datetime
import pytest
from conftest import client_for,book,execute,row


def test_ST_2_1_AC1_create_two(env):
    app,_=env
    result=book(client_for(app),q=2)
    assert result.status_code==201 and result.json['status']=='confirmed'
    assert result.json['reservation_no'].startswith('TY-')
    assert row(app,'SELECT reserved_quantity FROM slot_inventory')['reserved_quantity']==2


def test_ST_2_1_AC2_stale_page(env):
    app,_=env;a,b=client_for(app),client_for(app,3)
    execute(app,'UPDATE slot_inventory SET capacity=1 WHERE id=1')
    assert a.get('/equipment/1/slots').json['items'][0]['available']==1
    assert book(b).status_code==201
    assert book(a).json['error']['code']=='INSUFFICIENT_CAPACITY'


@pytest.mark.parametrize('condition',['inactive','closed','started','out_of_window'])
def test_ST_2_1_AC3_invalid_resource(env,condition):
    app,moment=env
    if condition=='inactive':execute(app,'UPDATE equipment SET is_active=0')
    elif condition=='closed':execute(app,'UPDATE slot_inventory SET is_open=0')
    elif condition=='started':moment[0]=datetime.fromisoformat('2026-12-06T08:00:00+08:00')
    else:execute(app,"UPDATE slot_inventory SET business_date='2026-12-13'")
    assert book(client_for(app)).status_code in (400,409)
    assert row(app,'SELECT COUNT(*) n FROM reservations')['n']==0


def test_ST_2_1_AC4_client_key_contract_and_detail(env):
    app,_=env;c=client_for(app)
    first=book(c);again=book(c)
    assert again.json['id']==first.json['id']
    assert c.get('/reservations/'+str(first.json['id']),headers={'Accept':'text/html'}).status_code==200
    js=c.get('/static/app.js').get_data(as_text=True)
    assert 'form.dataset.signature' in js and "form.dataset.key" in js


def test_malformed_json_and_unknown_slot(env):
    app,_=env;c=client_for(app)
    assert c.post('/reservations',json=[],headers={'X-CSRF-Token':'test-csrf-token'}).status_code==400
    assert book(c,slot=999).status_code==404
