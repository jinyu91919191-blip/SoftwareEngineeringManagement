"""Reproduce installation in a new venv and a copy with no database/cache.

Optional --wheelhouse uses pre-downloaded wheels instead of network; record this distinction.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parents[1]


def main():
    p=argparse.ArgumentParser();p.add_argument('--wheelhouse');p.add_argument('--output',default='evidence/clean-install.json');a=p.parse_args()
    target=Path(a.output);target.parent.mkdir(parents=True,exist_ok=True)
    start=time.perf_counter();steps=[]
    with tempfile.TemporaryDirectory(prefix='sports-clean-') as temp:
        source=Path(temp)/'sports-equipment-reservation'
        shutil.copytree(ROOT,source,ignore=shutil.ignore_patterns('instance','.venv','__pycache__','.pytest_cache','.coverage','evidence'))
        venv=Path(temp)/'venv';subprocess.run([sys.executable,'-m','venv',str(venv)],check=True,capture_output=True)
        python=venv/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
        command=[str(python),'-m','pip','install']
        if a.wheelhouse:command.extend(['--no-index','--find-links',str(Path(a.wheelhouse).resolve())])
        command.extend(['-r','requirements.txt'])
        installed=subprocess.run(command,cwd=source,text=True,capture_output=True,check=True)
        pip_check=subprocess.run([str(python),'-m','pip','check'],cwd=source,text=True,capture_output=True,check=True)
        verified=subprocess.run([str(python),'scripts/verify_startup.py'],cwd=source,text=True,capture_output=True,check=True)
        first_ready=time.perf_counter()-start
        # Includes the full automated regression in the new isolated environment.
        tests=subprocess.run([str(python),'-m','pytest','-q','--junitxml=evidence/clean-pytest.xml'],cwd=source,text=True,capture_output=True,check=True)
        report={'executed_at_utc':datetime.now(timezone.utc).isoformat(),'python':sys.version,'platform':platform.platform(),'os_release':platform.freedesktop_os_release() if hasattr(platform,'freedesktop_os_release') else {},
                'isolation':'new source copy; no database/cache; new venv; real HTTP subprocess login/booking and restart; full pytest',
                'dependency_source':'pre-downloaded local wheels (network download time excluded)' if a.wheelhouse else 'pip network/index',
                'install_and_first_booking_seconds':round(first_ready,3),'under_ten_minutes':first_ready<600,'total_including_pytest_seconds':round(time.perf_counter()-start,3),
                'requirements_sha256':hashlib.sha256((ROOT/'requirements.txt').read_bytes()).hexdigest(),
                'pip_check':pip_check.stdout.strip(),'startup':json.loads((source/'evidence/startup-http.json').read_text()),
                'pytest_stdout':tests.stdout.strip(),'passed':True,'independent_human_check':'pending','target_ubuntu_check':'not performed; actual OS above'}
        target.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
        (target.parent/'clean-install-pip.log').write_text(installed.stdout+installed.stderr)
        shutil.copy(source/'evidence/clean-pytest.xml',target.parent/'clean-pytest.xml')
        print(json.dumps({'passed':True,'install_and_first_booking_seconds':round(first_ready,3),'pytest':tests.stdout.strip()},ensure_ascii=False))


if __name__=='__main__':main()
