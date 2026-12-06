from conftest import client_for,execute


def test_ST_1_2_AC1_pagination_and_inactive(env):
    app,_=env
    for i in range(25):
        execute(app,'INSERT INTO equipment(name,unit,total_quantity,is_active) VALUES(?,?,?,?)',(f'篮球-{i}','个',3,0 if i==0 else 1))
    c=client_for(app)
    result=c.get('/equipment').json
    assert result['total']==25 and len(result['items'])==20
    assert len(c.get('/equipment?page=2').json['items'])==5
    assert c.get('/equipment?per_page=10000').json['per_page']==100
    assert c.get('/equipment?page=0').status_code==400


def test_ST_1_2_AC2_search_literal_and_empty(env):
    app,_=env;c=client_for(app)
    execute(app,"INSERT INTO equipment(name,unit,total_quantity) VALUES('排球','个',3)")
    assert c.get('/equipment?q=篮球').json['total']==1
    assert c.get('/equipment?q=不存在').json['items']==[]
    assert c.get('/equipment?q=%25').json['total']==0
    assert c.get('/equipment?q=%27%20OR%201=1--').json['total']==0


def test_ST_1_2_AC3_not_found(env):
    app,_=env;c=client_for(app)
    assert c.get('/equipment/9999').status_code==404
    execute(app,'UPDATE equipment SET is_active=0 WHERE id=1')
    assert c.get('/equipment/1').status_code==404
    assert c.get('/equipment/1/slots').status_code==404


def test_ST_1_2_AC4_escape_template(env):
    app,_=env;c=client_for(app)
    execute(app,'UPDATE equipment SET description=? WHERE id=1',('<script>alert(1)</script>',))
    response=c.get('/equipment/1',headers={'Accept':'text/html'})
    assert response.status_code==200
    assert b'&lt;script&gt;' in response.data and b'<script>alert' not in response.data
    assert "script-src 'self'" in response.headers['Content-Security-Policy']
