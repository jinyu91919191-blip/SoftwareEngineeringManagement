"""NFR-03 real HTTP mixed load, seeded 1,000 equipment / 10,000 historical bookings.

Usage: python tests/performance/benchmark.py --warmup 10 --duration 60 --workers 20
Isolates the benchmark in a temporary database; never uses the demo database.
"""
import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timedelta,timezone
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import resource
import secrets
import socket
import subprocess
import sys
import tempfile
import threading
import time
from zoneinfo import ZoneInfo
import requests

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from app import create_app,clock
from app.repositories.db import get_db
from werkzeug.security import generate_password_hash


def setup(path,secret):
    app=create_app({'SECRET_KEY':secret,'DATABASE':str(path)})
    result=app.test_cli_runner().invoke(args=['init-db']);assert result.exit_code==0
    with app.app_context():
        db=get_db();db.execute('BEGIN IMMEDIATE')
        ph=generate_password_hash(secrets.token_hex(24))
        db.executemany('INSERT INTO users(id,student_no,password_hash,role) VALUES(?,?,?,?)',[(i,f'perf-{i}',ph,'student') for i in range(1,201)])
        db.executemany('INSERT INTO equipment(id,name,unit,total_quantity) VALUES(?,?,?,?)',[(i,f'测试器材{i:04}','件',100000) for i in range(1,1001)])
        historical=(clock.business_day()-timedelta(days=1)).isoformat()
        future=clock.business_day()+timedelta(days=1)
        start,end=clock.bounds(future,'S1')
        old_start,old_end=clock.bounds(clock.business_day()-timedelta(days=1),'S1')
        for eid in range(1,1001):
            old_id=db.execute('INSERT INTO slot_inventory(equipment_id,business_date,slot_code,start_at,end_at,capacity,reserved_quantity) VALUES(?,?,?,?,?,100000,10)',(eid,historical,'S1',old_start,old_end)).lastrowid
            db.executemany("INSERT INTO reservations(reservation_no,user_id,slot_id,quantity,status,created_at) VALUES(?,?,?,1,'returned',?)",[(f'PERF-HIST-{eid}-{j}',j+1,old_id,old_start) for j in range(10)])
            db.execute('INSERT INTO slot_inventory(equipment_id,business_date,slot_code,start_at,end_at,capacity) VALUES(?,?,?,?,?,100000)',(eid,future.isoformat(),'S1',start,end))
        db.commit()
        return future.isoformat()


def main():
    p=argparse.ArgumentParser();p.add_argument('--warmup',type=float,default=10);p.add_argument('--duration',type=float,default=60);p.add_argument('--workers',type=int,default=20);p.add_argument('--output',default='evidence/performance');a=p.parse_args()
    output=Path(a.output);output.mkdir(parents=True,exist_ok=True)
    allowed=sorted(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else []
    affinity=allowed[:2]
    if affinity:os.sched_setaffinity(0,affinity)
    secret=secrets.token_hex(32)
    with tempfile.TemporaryDirectory(prefix='sports-perf-') as temp:
        dbpath=Path(temp)/'perf.sqlite3';day=setup(dbpath,secret)
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        env=dict(os.environ,SPORTS_SECRET_KEY=secret,SPORTS_DATABASE=str(dbpath),PORT=str(port));env.pop('SPORTS_HTTPS',None)
        # On Linux constrain server address space to 4 GiB, without claiming a 4 GB VM.
        def limits():resource.setrlimit(resource.RLIMIT_AS,(4*1024**3,4*1024**3))
        with open(output/'server.log','w') as log:
            proc=subprocess.Popen([sys.executable,'run.py'],cwd=ROOT,env=env,stdout=log,stderr=log,preexec_fn=limits if os.name=='posix' else None)
            url=f'http://127.0.0.1:{port}'
            try:
                for _ in range(100):
                    try:
                        if requests.get(url+'/auth/login?format=json',timeout=1).status_code==200:break
                    except requests.RequestException:pass
                    time.sleep(.1)
                else:raise RuntimeError('performance server startup failed')
                serializer=create_app({'SECRET_KEY':secret,'DATABASE':str(dbpath)}).session_interface.get_signing_serializer(create_app({'SECRET_KEY':secret,'DATABASE':str(dbpath)}))
                clients=[]
                for i in range(a.workers):
                    c=requests.Session();c.cookies.set('session',serializer.dumps({'user_id':i+1,'session_version':0,'csrf_token':'perf-test-token'}),domain='127.0.0.1',path='/');clients.append(c)
                # Authentication correctness is covered separately. Signed sessions exclude password hashing from endpoint latency.
                stop_at=[0.0]
                def phase(duration,capture):
                    barrier=threading.Barrier(a.workers);stop_at[0]=time.perf_counter()+duration
                    def worker(i):
                        rows=[];c=clients[i];barrier.wait();n=0
                        while time.perf_counter()<stop_at[0]:
                            kind=['catalog','slots','booking'][n%3];eid=(i*37+n)%1000+1
                            started=time.perf_counter()
                            try:
                                if kind=='catalog':r=c.get(url+'/equipment',timeout=15)
                                elif kind=='slots':r=c.get(url+f'/equipment/{eid}/slots',params={'date':day},timeout=15)
                                else:r=c.post(url+'/reservations',json={'slot_id':eid*2,'quantity':1},headers={'X-CSRF-Token':'perf-test-token','Idempotency-Key':f'perf-{i}-{secrets.token_hex(12)}'},timeout=15)
                                status=r.status_code;code=r.json().get('error',{}).get('code','')
                            except (requests.RequestException,ValueError):status=0;code='NETWORK_ERROR'
                            if capture:rows.append((i,kind,time.perf_counter()-started,status,code))
                            n+=1
                        return rows
                    with ThreadPoolExecutor(max_workers=a.workers) as pool:return [r for batch in pool.map(worker,range(a.workers)) for r in batch]
                phase(a.warmup,False);measurement_start=time.perf_counter();rows=phase(a.duration,True);elapsed=time.perf_counter()-measurement_start
            finally:
                proc.terminate()
                try:proc.wait(timeout=5)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()
        with open(output/'requests.csv','w',newline='') as f:
            writer=csv.writer(f);writer.writerow(['worker','endpoint','seconds','status','error_code']);writer.writerows(rows)
        summary={}
        for kind in ['catalog','slots','booking']:
            subset=[r for r in rows if r[1]==kind];latencies=sorted(r[2]*1000 for r in subset)
            codes={str(s):sum(r[3]==s for r in subset) for s in sorted({r[3] for r in subset})}
            summary[kind]={'requests':len(subset),'p95_ms':round(latencies[max(0,__import__('math').ceil(.95*len(latencies))-1)],3),'status_counts':codes}
        unexpected=sum(1 for r in rows if r[3]==0 or r[3]>=500)
        bad_4xx=sum(1 for r in rows if 400<=r[3]<500 and not(r[1]=='booking' and r[3]==409 and r[4] in ('DUPLICATE_RESERVATION','INSUFFICIENT_CAPACITY')))
        passed=summary['catalog']['p95_ms']<=500 and summary['slots']['p95_ms']<=500 and summary['booking']['p95_ms']<=1000 and unexpected/len(rows)<.01 and bad_4xx==0
        report={'executed_at_utc':datetime.now(timezone.utc).isoformat(),'python':sys.version,'platform':platform.platform(),'sqlite':__import__('sqlite3').sqlite_version,'flask':importlib.metadata.version('Flask'),
                'host_logical_cpus':os.cpu_count(),'load_and_server_cpu_affinity':affinity,'server_address_space_limit_bytes':4*1024**3,
                'resource_limit_note':'process affinity limited to two logical CPUs; server virtual address space capped at 4 GiB; host is not a dedicated 2-vCPU/4-GB Ubuntu VM',
                'workload':{'initial_equipment':1000,'initial_reservations':10000,'concurrent_workers':a.workers,'warmup_seconds':a.warmup,'measurement_seconds':a.duration,'actual_elapsed_seconds':round(elapsed,3),'mix':'catalog / slots / booking cyclic 1:1:1 per worker','successful_bookings_increase_dataset':True,'session_setup':'signed test sessions; login hashing excluded'},
                'endpoints':summary,'total_requests':len(rows),'unexpected_errors':unexpected,'unexpected_error_rate':unexpected/len(rows),'unexpected_4xx':bad_4xx,'local_thresholds_passed':passed,'dedicated_target_vm_validation':'pending'}
        (output/'summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps(report,ensure_ascii=False,indent=2))
        if not passed:raise SystemExit(1)


if __name__=='__main__':main()
