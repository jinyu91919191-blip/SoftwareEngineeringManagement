import json
import os
import subprocess
import sys
from conftest import client_for,book,row,post,evidence


def test_ST_3_4_AC4_new_process_preserves_reservation(env):
    from datetime import datetime
    app,moment=env;c=client_for(app);rid=book(c).json['id']
    moment[0]=datetime.fromisoformat('2026-12-06T08:00:00+08:00')
    admin=client_for(app,1)
    assert post(admin,f'/admin/reservations/{rid}/checkout').status_code==200
    assert post(admin,f'/admin/reservations/{rid}/return').status_code==200
    before=row(app,'SELECT * FROM reservations WHERE id=?',(rid,))
    # A fresh interpreter opens the same database: no in-memory persistence shortcut.
    code='''import json,sys
from app import create_app
from app.repositories.db import get_db
a=create_app({'SECRET_KEY':'subprocess-test-'+ 'b'*40,'DATABASE':sys.argv[1]})
with a.app_context():
 print(json.dumps(dict(get_db().execute('SELECT * FROM reservations WHERE id=?',(int(sys.argv[2]),)).fetchone())))
'''
    output=subprocess.check_output([sys.executable,'-c',code,app.config['DATABASE'],str(rid)],text=True)
    after=json.loads(output)
    assert before==after and after['status']=='returned'
    evidence('persistence.json',{'method':'fresh Python subprocess opens same SQLite file','before':before,'after':after,'passed':True,'independent_human_check':'pending'})


def test_init_db_is_non_destructive(env):
    app,_=env;c=client_for(app);rid=book(c).json['id']
    result=app.test_cli_runner().invoke(args=['init-db'])
    assert result.exit_code==0 and '保留' in result.output
    assert row(app,'SELECT id FROM reservations WHERE id=?',(rid,))['id']==rid


def test_demo_seed_requires_password_and_is_idempotent(env,monkeypatch):
    app,_=env;runner=app.test_cli_runner()
    monkeypatch.delenv('SPORTS_DEMO_PASSWORD',raising=False)
    assert runner.invoke(args=['seed-demo']).exit_code!=0
    monkeypatch.setenv('SPORTS_DEMO_PASSWORD','fictional-demo-pass-123')
    assert runner.invoke(args=['seed-demo']).exit_code==0
    count=row(app,'SELECT COUNT(*) n FROM slot_inventory')['n']
    assert runner.invoke(args=['seed-demo']).exit_code==0
    assert row(app,'SELECT COUNT(*) n FROM slot_inventory')['n']==count


def test_pages_render_for_both_roles(env):
    app,_=env;student,admin=client_for(app),client_for(app,1)
    rid=book(student).json['id']
    for c,path in [(student,'/equipment'),(student,'/equipment/1'),(student,'/reservations'),(student,f'/reservations/{rid}'),(admin,'/admin'),(admin,'/admin/equipment/1'),(admin,'/admin/reservations')]:
        result=c.get(path,headers={'Accept':'text/html'})
        assert result.status_code==200 and b'<!doctype html>' in result.data
