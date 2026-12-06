from conftest import client_for,post,book,row,execute


def test_ST_3_1_AC1_create_equipment_and_unique_slot(env):
    app,_=env;a=client_for(app,1)
    item=post(a,'/admin/equipment',{'name':'乒乓球拍','unit':'支','total_quantity':8}).json
    eid=item['id'];url=f'/admin/equipment/{eid}/slots/2026-12-07/S2'
    assert post(a,url,{'capacity':6,'is_open':True},method='PUT').status_code==200
    assert post(a,url,{'capacity':5,'is_open':False},method='PUT').status_code==200
    assert row(app,'SELECT COUNT(*) n FROM slot_inventory WHERE equipment_id=?',(eid,))['n']==1
    assert row(app,'SELECT capacity FROM slot_inventory WHERE equipment_id=?',(eid,))['capacity']==5


def test_ST_3_1_AC2_capacity_limits(env):
    app,_=env;a=client_for(app,1);book(client_for(app),q=2);book(client_for(app,3),q=2)
    url='/admin/equipment/1/slots/2026-12-06/S1'
    for capacity in [3,6]:
        assert post(a,url,{'capacity':capacity,'is_open':True},method='PUT').status_code==409
    assert row(app,'SELECT capacity FROM slot_inventory')['capacity']==5
    for capacity in [4,5]:
        assert post(a,url,{'capacity':capacity,'is_open':True},method='PUT').status_code==200


def test_ST_3_1_AC3_total_and_delisting_existing_booking(env):
    from datetime import datetime
    app,moment=env;a,c=client_for(app,1),client_for(app);rid=book(c,q=2).json['id']
    assert post(a,'/admin/equipment/1',{'total_quantity':4},method='PATCH').status_code==409
    assert post(a,'/admin/equipment/1',{'is_active':False},method='PATCH').status_code==200
    assert post(a,'/admin/equipment/1/slots/2026-12-06/S1',{'capacity':5,'is_open':False},method='PUT').status_code==200
    assert c.get(f'/reservations/{rid}').status_code==200
    moment[0]=datetime.fromisoformat('2026-12-06T08:00:00+08:00')
    assert post(a,f'/admin/reservations/{rid}/checkout').status_code==200
    # Closed slots are conservatively included in the unended quota constraint.
    assert post(a,'/admin/equipment/1',{'total_quantity':1},method='PATCH').status_code==409
    assert a.delete('/admin/equipment/1',headers={'X-CSRF-Token':'test-csrf-token'}).status_code==405


def test_admin_bad_inputs(env):
    app,_=env;a=client_for(app,1)
    assert post(a,'/admin/equipment',{'name':'x','unit':'个','total_quantity':True}).status_code==400
    assert post(a,'/admin/equipment/1',{'is_active':'false'},method='PATCH').status_code==400
    assert post(a,'/admin/equipment/1/slots/2026-12-06/S9',{'capacity':1,'is_open':True},method='PUT').status_code==400
    assert post(a,'/admin/equipment/1/slots/2026-12-13/S1',{'capacity':1,'is_open':True},method='PUT').status_code==400


def test_total_can_change_without_modifying_historical_quota(env):
    from datetime import datetime
    app,moment=env;a=client_for(app,1)
    moment[0]=datetime.fromisoformat('2026-12-06T10:00:00+08:00')
    assert post(a,'/admin/equipment/1',{'total_quantity':3},method='PATCH').status_code==200
    assert row(app,'SELECT capacity FROM slot_inventory')['capacity']==5
