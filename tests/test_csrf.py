import pytest
from conftest import client_for,book,post,row


@pytest.mark.parametrize('method,path',[
 ('POST','/auth/login'),('POST','/auth/logout'),('POST','/reservations'),
 ('POST','/reservations/1/cancel'),('POST','/admin/equipment'),
 ('PATCH','/admin/equipment/1'),('PUT','/admin/equipment/1/slots/2026-12-06/S1'),
 ('POST','/admin/reservations/1/checkout'),('POST','/admin/reservations/1/return')])
def test_NFR02_every_mutation_requires_csrf(env,method,path):
    app,_=env
    c=client_for(app,1)
    response=c.open(path,method=method,json={})
    assert response.status_code==403 and response.json['error']['code']=='CSRF_REJECTED'
    assert row(app,'SELECT COUNT(*) AS n FROM audit_events')['n']==0


def test_csrf_rotates_on_login_and_cannot_be_reused(env):
    from conftest import PASSWORD
    app,_=env
    c=app.test_client(); token=c.get('/auth/login?format=json').json['csrf_token']
    assert c.post('/auth/login',json={'student_no':'admin','password':PASSWORD},headers={'X-CSRF-Token':token}).status_code==200
    assert c.post('/admin/equipment',json={},headers={'X-CSRF-Token':token}).status_code==403


def test_GET_cannot_cancel(env):
    app,_=env
    c=client_for(app); rid=book(c).json['id']
    assert c.get(f'/reservations/{rid}/cancel').status_code==405
    assert row(app,'SELECT status FROM reservations WHERE id=?',(rid,))['status']=='confirmed'


def test_non_ascii_csrf_is_rejected_not_server_error(env):
    app,_=env
    result=client_for(app).post('/reservations',json={},headers={'X-CSRF-Token':'无效令牌'})
    assert result.status_code==403
