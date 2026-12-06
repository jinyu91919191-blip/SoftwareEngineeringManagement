import os
import secrets
from datetime import timedelta
from pathlib import Path
import click
from werkzeug.security import generate_password_hash
from app import clock
from app.repositories.db import get_db, execute, one
from app.services.transactions import atomic


def register_cli(app):
    @app.cli.command('init-db')
    def init_db():
        """Create schema without deleting existing data."""
        db = get_db()
        if one("SELECT name FROM sqlite_master WHERE type='table' AND name='schema_version'"):
            if one('SELECT version FROM schema_version')['version'] != 1:
                raise click.ClickException('数据库模式版本不兼容，请先备份并迁移。')
            click.echo('数据库已初始化；保留已有数据。')
            return
        if one("SELECT name FROM sqlite_master WHERE type='table'"):
            raise click.ClickException('检测到未知数据库，不覆盖。')
        db.executescript('BEGIN IMMEDIATE;\n' + Path(app.root_path, 'schema.sql').read_text() + '\nCOMMIT;')
        click.echo('数据库初始化完成。')

    @app.cli.command('seed-demo')
    def seed_demo():
        """Seed fictional accounts and today's seven-day inventory; no destructive reset."""
        password = os.environ.get('SPORTS_DEMO_PASSWORD')
        if not password or len(password) < 10:
            raise click.ClickException('请先设置 SPORTS_DEMO_PASSWORD（至少 10 字符）；该变量仅用于演示账号初始化。')
        seed(password)
        click.echo('演示账号：admin、20260001、20260002、20260003。密码取自环境变量，不会打印；已有账号不改密码。')


@atomic
def seed(password):
    for account, role in [('admin', 'admin')] + [(f'2026000{i}', 'student') for i in range(1,4)]:
        if not one('SELECT id FROM users WHERE student_no=?', (account,)):
            execute('INSERT INTO users(student_no,password_hash,role) VALUES(?,?,?)', (account, generate_password_hash(password), role))
    if not one('SELECT id FROM equipment LIMIT 1'):
        for name, unit, quantity, description in [('篮球','个',10,'室外活动用球，请按预约时段领取并及时归还。'),('排球','个',8,'适用于日常体育活动。'),('羽毛球拍','支',12,'按支预约，不含羽毛球。'),('足球','个',6,'请勿在非运动场地使用。')]:
            execute('INSERT INTO equipment(name,unit,total_quantity,description) VALUES(?,?,?,?)', (name,unit,quantity,description))
    for item in get_db().execute('SELECT * FROM equipment').fetchall():
        for offset in range(7):
            day = clock.business_day() + timedelta(days=offset)
            for code in clock.SLOTS:
                start,end = clock.bounds(day,code)
                execute('INSERT OR IGNORE INTO slot_inventory(equipment_id,business_date,slot_code,start_at,end_at,capacity) VALUES(?,?,?,?,?,?)', (item['id'],day.isoformat(),code,start,end,item['total_quantity']))
