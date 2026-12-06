"""Prepare incomplete X/Y baselines; does not run an LLM or generate experiment results.

python experiments/A/prepare_baselines.py --output /absolute/path/outside-this-project
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[2]
BASE_TRANSITION = '''@atomic
def transition(rid, action):
    # Both target features intentionally absent from the common baseline.
    if action in ('cancel', 'return'):
        raise DomainError('NOT_IMPLEMENTED', '实验基线：目标功能尚未实现', 501)
    user = require('admin')
    _expire()
    row = _reservation(rid)
    if row['status'] == 'checked_out':
        return row
    if row['status'] != 'confirmed':
        raise DomainError('INVALID_STATE', '当前预约状态不允许领取')
    moment = clock.stamp()
    if not row['start_at'] <= moment < row['end_at']:
        raise DomainError('OUTSIDE_PICKUP_WINDOW', '请在预约时段内领取')
    if execute('UPDATE equipment SET checked_out_quantity=checked_out_quantity+? WHERE id=? AND checked_out_quantity+?<=total_quantity', (row['quantity'], row['equipment_id'], row['quantity'])).rowcount != 1:
        raise DomainError('INSUFFICIENT_PHYSICAL', '实物不足，请联系管理员')
    execute('UPDATE reservations SET status=?,checked_out_at=? WHERE id=? AND status=?', ('checked_out', moment, rid, 'confirmed'))
    audit('reservation.checkout', 'reservation', rid, {'status':'confirmed'}, {'status':'checked_out'})
    return _reservation(rid)
'''


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--output', required=True)
    args = p.parse_args()
    out = Path(args.output).expanduser().resolve()
    if out == ROOT or ROOT in out.parents:
        p.error('请使用项目目录之外的新目录，防止Y读取相邻规划文件或递归复制。')
    if out.exists():
        p.error('输出目录已存在；请指定新目录，不覆盖实验记录。')
    out.mkdir(parents=True)
    source = (ROOT/'app/services/business.py').read_text()
    tree = ast.parse(source)
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'transition')
    first = min([node.lineno] + [d.lineno for d in node.decorator_list]) - 1
    lines = source.splitlines(keepends=True)
    baseline = ''.join(lines[:first]) + BASE_TRANSITION + '\n' + ''.join(lines[node.end_lineno:])
    compile(baseline, 'business.py', 'exec')
    manifest = {'status':'baselines_prepared_not_experiment_run', 'common_business_sha256':hashlib.sha256(baseline.encode()).hexdigest(), 'conditions':{}}
    for condition in ('X','Y'):
        target = out/condition
        target.mkdir()
        shutil.copytree(ROOT/'app', target/'app', ignore=shutil.ignore_patterns('__pycache__'))
        (target/'app/services/business.py').write_text(baseline)
        for name in ('requirements.txt','run.py','pytest.ini'):
            shutil.copy(ROOT/name,target/name)
        (target/'tests').mkdir()
        shutil.copy(ROOT/'tests/conftest.py',target/'tests/conftest.py')
        shutil.copy(ROOT/'tests/test_auth.py',target/'tests/test_auth.py')
        (target/'RUN.md').write_text('Python 3.12；安装 requirements.txt。设置 SPORTS_SECRET_KEY 和 SPORTS_DEMO_PASSWORD，执行 python -m flask --app app init-db、seed-demo 后运行 python run.py。基础身份测试：python -m pytest tests/test_auth.py。两个目标状态迁移尚未实现。\n')
        if condition == 'X':
            plan=target/'planning';plan.mkdir()
            for name in ('PRD.md','architecture.md'):
                shutil.copy(ROOT/'_bmad-output/planning-artifacts'/name,plan/name)
            shutil.copy(ROOT/'_bmad-output/project-context.md',plan/'project-context.md')
            shutil.copy(ROOT/'_bmad-output/planning-artifacts/stories/ST-2.3.md',plan/'ST-2.3.md')
        manifest['conditions'][condition]={'directory':condition,'target_story':'ST-2.3' if condition=='X' else 'ST-3.4','planning_supplied':condition=='X'}
    # Review reference is disclosed only after the implementation stage.
    review=out/'reviewer-reference'
    shutil.copytree(ROOT/'tests',review/'tests',ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copytree(ROOT/'_bmad-output',review/'_bmad-output')
    shutil.copytree(ROOT/'docs',review/'docs')
    (out/'baseline-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'output':str(out),'baseline_sha256':manifest['common_business_sha256'],'next':'在独立新会话分别实施X取消/Y归还，保留模型与提示记录；不得读取reviewer-reference直至统一评审。'},ensure_ascii=False))


if __name__ == '__main__':
    main()
