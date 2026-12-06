"""Optional real-browser smoke. Requires playwright + Chromium, separate from pytest.

python scripts/browser_smoke.py --python .venv/bin/python
"""
import argparse
from datetime import datetime,timedelta
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.request
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]


def main():
    p=argparse.ArgumentParser();p.add_argument('--python',required=True);p.add_argument('--output',default='evidence/ui');a=p.parse_args()
    out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
    errors=[];steps=[]
    with tempfile.TemporaryDirectory(prefix='sports-browser-') as temp:
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        password=secrets.token_urlsafe(20)
        env=dict(os.environ,SPORTS_SECRET_KEY=secrets.token_hex(32),SPORTS_DEMO_PASSWORD=password,SPORTS_DATABASE=str(Path(temp)/'demo.sqlite3'),PORT=str(port));env.pop('SPORTS_HTTPS',None)
        for args in [['-m','flask','--app','app','init-db'],['-m','flask','--app','app','seed-demo']]:
            subprocess.run([a.python]+args,cwd=ROOT,env=env,check=True,capture_output=True)
        with open(Path(temp)/'server.log','w') as log:
            proc=subprocess.Popen([a.python,'run.py'],cwd=ROOT,env=env,stdout=log,stderr=log)
            url=f'http://127.0.0.1:{port}'
            try:
                for _ in range(100):
                    try:
                        urllib.request.urlopen(url+'/auth/login?format=json',timeout=1);break
                    except Exception:time.sleep(.05)
                with sync_playwright() as playwright:
                    browser=playwright.chromium.launch(headless=True,args=['--no-sandbox'],executable_path=None)
                    page=browser.new_page(viewport={'width':1440,'height':1000})
                    page.on('pageerror',lambda e:errors.append(str(e)))
                    def login(account):
                        page.goto(url+'/auth/login');page.get_by_label('学号 / 管理账号').fill(account);page.get_by_label('密码',exact=True).fill(password)
                        page.get_by_role('button',name='登录',exact=True).click();page.wait_for_url('**/equipment')
                    login('20260001');steps.append('student login via real form')
                    page.screenshot(path=str(out/'student-catalog.png'),full_page=True)
                    page.get_by_role('link',name='查看时段 →').first.click()
                    tomorrow=(datetime.now(ZoneInfo('Asia/Shanghai')).date()+timedelta(days=1)).isoformat()
                    page.get_by_label('预约日期').fill(tomorrow);page.get_by_role('button',name='查看日期').click()
                    page.screenshot(path=str(out/'student-slots.png'),full_page=True)
                    page.get_by_role('button',name='预约',exact=True).first.click();page.wait_for_url('**/reservations/*')
                    assert page.get_by_text('已确认',exact=True).is_visible();steps.append('student books next-day slot')
                    page.on('dialog',lambda dialog:dialog.accept())
                    page.get_by_role('button',name='取消预约',exact=True).click();page.wait_for_load_state('networkidle')
                    assert page.get_by_text('已取消',exact=True).is_visible();steps.append('student cancels reservation')
                    page.get_by_role('button',name='退出',exact=True).click();page.wait_for_url('**/auth/login')
                    login('admin');page.get_by_role('link',name='资源管理',exact=True).click();page.wait_for_url('**/admin')
                    page.screenshot(path=str(out/'admin-resources.png'),full_page=True)
                    page.get_by_label('名称',exact=True).fill('跳绳');page.get_by_label('总实物量',exact=True).fill('6')
                    page.get_by_label('使用说明',exact=True).fill('浏览器自动化创建的虚构器材')
                    page.get_by_role('button',name='新增器材',exact=True).click();page.wait_for_load_state('networkidle')
                    assert page.get_by_text('跳绳',exact=True).is_visible();steps.append('admin creates equipment via form')
                    page.get_by_role('link',name='编辑与时段配额 →').last.click();page.wait_for_load_state('networkidle')
                    page.get_by_label('配额日期').fill(tomorrow);page.get_by_role('button',name='切换日期').click()
                    form=page.locator('form.slot-editor').first;form.get_by_label('配额',exact=True).fill('4');form.get_by_label('开放',exact=True).check();form.get_by_role('button',name='保存时段').click();page.wait_for_load_state('networkidle')
                    assert page.locator('form.slot-editor').first.get_by_label('配额',exact=True).input_value()=='4';steps.append('admin sets next-day quota via form')
                    page.get_by_role('link',name='预约与履约',exact=True).click();page.wait_for_url('**/admin/reservations')
                    assert page.get_by_text('已取消',exact=True).count()>=1
                    steps.append('admin views reservation history')
                    page.set_viewport_size({'width':390,'height':844});page.goto(url+'/equipment')
                    page.screenshot(path=str(out/'mobile-catalog.png'),full_page=True)
                    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                    steps.append('390px mobile catalog has no horizontal overflow')
                    browser.close()
            finally:
                proc.terminate();proc.wait(timeout=5)
    result={'executed_at':datetime.now(ZoneInfo('UTC')).isoformat(),'browser':'Playwright Chromium headless','steps':steps,'javascript_errors':errors,'passed':not errors}
    (out/'browser-smoke.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
    assert not errors


if __name__=='__main__':main()
