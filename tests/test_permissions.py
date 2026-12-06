import pytest
from conftest import client_for,post,book,row


@pytest.mark.parametrize('method,path,data',[
 ('POST','/admin/equipment',{'name':'x','unit':'个','total_quantity':1}),
 ('PATCH','/admin/equipment/1',{'is_active':False}),
 ('PUT','/admin/equipment/1/slots/2026-12-06/S1',{'capacity':1,'is_open':True}),
 ('POST','/admin/reservations/1/checkout',{}),('POST','/admin/reservations/1/return',{})])
def test_ST_3_1_AC4_and_NFR02_student_cannot_admin(env,method,path,data):
    app,_=env
    assert post(client_for(app),path,data,method=method).status_code==403


def test_ST_2_3_AC4_other_user_cancel_and_forged_role(env):
    app,_=env;a,b=client_for(app),client_for(app,3)
    rid=book(b).json['id']
    assert post(a,f'/reservations/{rid}/cancel',{'user_id':3,'role':'admin'}).status_code==404
    result=post(a,'/reservations',{'slot_id':1,'quantity':1,'user_id':3,'role':'admin'},key='forged-role-key-0001')
    assert result.status_code==201 and result.json['user_id']==2
    assert a.get('/admin/reservations').status_code==403
