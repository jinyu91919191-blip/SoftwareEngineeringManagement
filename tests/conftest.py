import os
from datetime import datetime
from pathlib import Path
import pytest
from werkzeug.security import generate_password_hash
from app import create_app, clock
from app.repositories.db import get_db

PASSWORD = 'Test-only-passphrase-8493'
HASH = generate_password_hash(PASSWORD)


@pytest.fixture
def env(tmp_path):
    moment = [datetime.fromisoformat('2026-12-06T07:00:00+08:00')]
    app = create_app({'TESTING': True, 'SECRET_KEY': 'test-only-' + 'a'*40,
                      'DATABASE': str(tmp_path / 'test.sqlite3'), 'CLOCK': lambda: moment[0]})
    runner = app.test_cli_runner()
    assert runner.invoke(args=['init-db']).exit_code == 0
    with app.app_context():
        db = get_db()
        db.execute('INSERT INTO users(id,student_no,password_hash,role) VALUES(1,?,?,?)', ('admin',HASH,'admin'))
        for uid in range(2,27):
            db.execute('INSERT INTO users(id,student_no,password_hash,role) VALUES(?,?,?,?)', (uid,f'2026{uid-1:04}',HASH,'student'))
        db.execute("INSERT INTO equipment(id,name,unit,description,total_quantity) VALUES(1,'篮球','个','日常运动使用',5)")
        start,end = clock.bounds(clock.business_day(), 'S1')
        db.execute("INSERT INTO slot_inventory(id,equipment_id,business_date,slot_code,start_at,end_at,capacity) VALUES(1,1,'2026-12-06','S1',?,?,5)", (start,end))
    return app, moment


def client_for(app, uid=2):
    client = app.test_client()
    # Test-only signed session fixture; login validation is independently covered.
    with client.session_transaction() as session:
        session.update(user_id=uid, session_version=0, csrf_token='test-csrf-token')
    return client


def post(client, path, data=None, method='POST', key=None):
    headers = {'X-CSRF-Token': 'test-csrf-token'}
    if key is not None:
        headers['Idempotency-Key'] = key
    return client.open(path, method=method, json=data or {}, headers=headers)


def book(client, slot=1, q=1, key='test-unique-key-000001'):
    return post(client, '/reservations', {'slot_id':slot,'quantity':q}, key=key)


def row(app, sql, args=()):
    with app.app_context():
        value = get_db().execute(sql,args).fetchone()
        return dict(value) if value else None


def execute(app, sql, args=()):
    with app.app_context():
        return get_db().execute(sql,args).lastrowid


def evidence(name, value):
    import json
    target = Path(os.environ.get('EVIDENCE_DIR','evidence'))
    target.mkdir(parents=True,exist_ok=True)
    (target/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
