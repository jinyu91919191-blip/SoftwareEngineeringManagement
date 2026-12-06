"""Automated README startup and actual HTTP process-restart persistence check."""
import argparse
import json
import os
import platform
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
import requests

ROOT=Path(__file__).resolve().parents[1]


def port():
    with socket.socket() as s:s.bind(('127.0.0.1',0));return s.getsockname()[1]


def start(env, log):
    proc=subprocess.Popen([sys.executable,'run.py'],cwd=ROOT,env=env,stdout=log,stderr=log)
    url='http://127.0.0.1:'+env['PORT']
    deadline=time.perf_counter()+15
    while time.perf_counter()<deadline:
        if proc.poll() is not None:raise RuntimeError('server exited during startup')
        try:
            if requests.get(url+'/auth/login?format=json',timeout=1).status_code==200:return proc,url
        except requests.RequestException:pass
        time.sleep(.05)
    proc.terminate();proc.wait(timeout=5)
    raise RuntimeError('startup timeout')


def stop(proc):
    proc.terminate()
    try:proc.wait(timeout=5)
    except subprocess.TimeoutExpired:proc.kill();proc.wait()


def login(url,password):
    client=requests.Session();token=client.get(url+'/auth/login?format=json').json()['csrf_token']
    r=client.post(url+'/auth/login',json={'student_no':'20260001','password':password},headers={'X-CSRF-Token':token})
    r.raise_for_status();return client,r.json()['csrf_token']


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',default='evidence/startup-http.json');args=parser.parse_args()
    started=time.perf_counter();commands=[]
    with tempfile.TemporaryDirectory(prefix='sports-startup-') as tmp:
        env=dict(os.environ,SPORTS_SECRET_KEY=secrets.token_hex(32),SPORTS_DEMO_PASSWORD=secrets.token_urlsafe(20),SPORTS_DATABASE=str(Path(tmp)/'new.sqlite3'),PORT=str(port()))
        env.pop('SPORTS_HTTPS',None)
        for command in [['-m','flask','--app','app','init-db'],['-m','flask','--app','app','seed-demo']]:
            result=subprocess.run([sys.executable]+command,cwd=ROOT,env=env,capture_output=True,text=True,check=True)
            commands.append({'command':'python '+' '.join(command),'stdout':result.stdout.strip()})
        with open(Path(tmp)/'server.log','w+') as log:
            proc,url=start(env,log)
            try:
                client,token=login(url,env['SPORTS_DEMO_PASSWORD'])
                day=(datetime.now(ZoneInfo('Asia/Shanghai')).date()+timedelta(days=1)).isoformat()
                sid=client.get(url+'/equipment/1/slots',params={'date':day}).json()['items'][0]['slot_id']
                response=client.post(url+'/reservations',json={'slot_id':sid,'quantity':1},headers={'X-CSRF-Token':token,'Idempotency-Key':'startup-http-restart-key'})
                assert response.status_code==201,response.text
                before=response.json()
                first_seconds=time.perf_counter()-started
            finally:stop(proc)
            proc,url=start(env,log)
            try:
                client,_=login(url,env['SPORTS_DEMO_PASSWORD'])
                response=client.get(url+f'/reservations/{before["id"]}')
                assert response.status_code==200
                after=response.json();assert before==after
            finally:stop(proc)
        output={'executed_at_utc':datetime.now(ZoneInfo('UTC')).isoformat(),'python':sys.version,'platform':platform.platform(),'os_release':platform.freedesktop_os_release(),
                'method':'new empty SQLite file; fresh HTTP server process; real login and booking; stop and start server; compare booking',
                'initialization_commands':commands,'startup_and_first_booking_seconds':round(first_seconds,3),'under_ten_minutes_excluding_dependency_install':first_seconds<600,
                'before':before,'after':after,'persistence_passed':True,'independent_human_acceptance':'pending','ubuntu_22_04_check':'not run; actual OS recorded above'}
        Path(args.output).parent.mkdir(parents=True,exist_ok=True);Path(args.output).write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps({'startup_seconds':first_seconds,'http_restart_persistence':True,'output':args.output},ensure_ascii=False))


if __name__=='__main__':main()
