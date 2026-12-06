import os
import pytest
from werkzeug.security import check_password_hash
from app import create_app
from conftest import PASSWORD,client_for,post,row


@pytest.mark.parametrize('account,role',[('admin','admin'),('20260001','student')])
def test_ST_1_1_AC1_successful_login(env,account,role):
    app,_=env
    client=app.test_client()
    token=client.get('/auth/login?format=json').json['csrf_token']
    result=client.post('/auth/login',json={'student_no':account,'password':PASSWORD},headers={'X-CSRF-Token':token})
    assert result.status_code==200 and result.json['role']==role
    assert result.json['csrf_token']!=token
    assert client.get('/equipment').status_code==200
    cookie=result.headers.get('Set-Cookie')
    assert 'HttpOnly' in cookie and 'SameSite=Lax' in cookie


@pytest.mark.parametrize('account,password',[('unknown','wrong'),('admin','wrong')])
def test_ST_1_1_AC2_bad_credentials(env,account,password):
    app,_=env
    c=app.test_client(); token=c.get('/auth/login?format=json').json['csrf_token']
    result=c.post('/auth/login',json={'student_no':account,'password':password},headers={'X-CSRF-Token':token})
    assert result.status_code==401 and result.json['error']['code']=='LOGIN_FAILED'
    assert c.get('/equipment').status_code==401
    stored=row(app,'SELECT password_hash FROM users WHERE student_no=?',('admin',))['password_hash']
    assert stored!=PASSWORD and check_password_hash(stored,PASSWORD)


def test_ST_1_1_AC3_logout_invalidates_other_sessions(env):
    app,_=env
    a,b=client_for(app),client_for(app)
    assert post(a,'/auth/logout').status_code==200
    assert a.get('/equipment').status_code==401
    assert b.get('/equipment').status_code==401


def test_ST_1_1_AC4_anonymous_json_and_page(env):
    app,_=env
    c=app.test_client()
    for path in ['/equipment','/equipment/1','/equipment/1/slots','/reservations','/admin/reservations']:
        assert c.get(path).status_code==401
    assert c.get('/equipment',headers={'Accept':'text/html'}).status_code==302


def test_missing_secret_fails_startup(monkeypatch):
    monkeypatch.delenv('SPORTS_SECRET_KEY',raising=False)
    with pytest.raises(RuntimeError):create_app()


def test_tampered_session_rejected(env):
    app,_=env
    c=client_for(app)
    c.set_cookie('session','tampered-cookie')
    assert c.get('/equipment').status_code==401
