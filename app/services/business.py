"""PRD business rules, authorization, state transitions and audit transactions."""
import hashlib
import json
import re
import sqlite3
import uuid
from datetime import date, datetime
from flask import g, has_request_context
from werkzeug.security import generate_password_hash
from app import clock
from app.errors import DomainError
from app.repositories.db import one, all_rows, execute
from app.services.transactions import atomic

STATES = ('confirmed', 'cancelled', 'checked_out', 'returned', 'no_show')


def require(role=None):
    user = getattr(g, 'user', None)
    if user is None:
        raise DomainError('LOGIN_REQUIRED', '请先登录', 401)
    if role and user['role'] != role:
        raise DomainError('FORBIDDEN', '没有该操作权限', 403)
    return user


def integer(value, minimum=0, maximum=100000):
    if type(value) is not int or not minimum <= value <= maximum:
        raise DomainError('INVALID_INPUT', f'请输入 {minimum}—{maximum} 范围的整数', 400)
    return value


def text(value, maximum, required=True):
    if not isinstance(value, str) or len(value.strip()) > maximum or (required and not value.strip()):
        raise DomainError('INVALID_INPUT', '文本内容为空或超出长度限制', 400)
    return value.strip()


def flag(value):
    if type(value) is not bool:
        raise DomainError('INVALID_INPUT', '开关必须为 true 或 false', 400)
    return int(value)


def day_value(value, check_window=True):
    try:
        day = date.fromisoformat(value)
        if day.isoformat() != value:
            raise ValueError()
    except (ValueError, TypeError):
        raise DomainError('INVALID_DATE', '日期格式应为 YYYY-MM-DD', 400)
    if check_window and not clock.window(day):
        raise DomainError('INVALID_DATE', '仅可选择今天起七个自然日', 400)
    return day


def audit(action, entity, entity_id, before, after, system=False):
    user = getattr(g, 'user', None)
    execute('INSERT INTO audit_events(actor_user_id,action,entity_type,entity_id,before_json,after_json,occurred_at,request_id) VALUES(?,?,?,?,?,?,?,?)',
            (None if system or user is None else user['id'], action, entity, entity_id,
             json.dumps(before, ensure_ascii=False) if before is not None else None,
             json.dumps(after, ensure_ascii=False), clock.stamp(), getattr(g, 'request_id', uuid.uuid4().hex)))


def _expire():
    moment = clock.stamp()
    expired = all_rows('SELECT r.* FROM reservations r JOIN slot_inventory s ON s.id=r.slot_id WHERE r.status=? AND s.end_at<=?', ('confirmed', moment))
    for row in expired:
        execute('UPDATE reservations SET status=? WHERE id=? AND status=?', ('no_show', row['id'], 'confirmed'))
        execute('UPDATE slot_inventory SET reserved_quantity=reserved_quantity-? WHERE id=?', (row['quantity'], row['slot_id']))
        audit('reservation.expire', 'reservation', row['id'], {'status': 'confirmed'}, {'status': 'no_show'}, system=True)
    return len(expired)


@atomic
def expire():
    return _expire()


def _reservation(rid):
    row = one('''SELECT r.*,s.equipment_id,s.business_date,s.slot_code,s.start_at,s.end_at,
      e.name,e.unit,u.student_no FROM reservations r JOIN slot_inventory s ON s.id=r.slot_id
      JOIN equipment e ON e.id=s.equipment_id JOIN users u ON u.id=r.user_id WHERE r.id=?''', (rid,))
    if row is None:
        raise DomainError('NOT_FOUND', '预约不存在', 404)
    result = dict(row)
    result['overdue'] = result['status'] == 'checked_out' and result['end_at'] <= clock.stamp()
    return result


@atomic
def create_reservation(slot_id, quantity, key):
    user = require('student')
    integer(slot_id, 1)
    integer(quantity, 1, 2)
    if not isinstance(key, str) or not re.fullmatch(r'[\x21-\x7e]{16,128}', key):
        raise DomainError('INVALID_KEY', '预约幂等键须为 16—128 位非空 ASCII 字符', 400)
    _expire()
    digest = hashlib.sha256(json.dumps({'slot_id': slot_id, 'quantity': quantity}, sort_keys=True).encode()).hexdigest()
    old = one('SELECT * FROM idempotency_requests WHERE user_id=? AND key=?', (user['id'], key))
    if old:
        if old['request_hash'] != digest:
            raise DomainError('IDEMPOTENCY_CONFLICT', '相同请求标识不能用于不同预约')
        return _reservation(old['reservation_id']), False
    slot = one('SELECT s.*,e.is_active FROM slot_inventory s JOIN equipment e ON e.id=s.equipment_id WHERE s.id=?', (slot_id,))
    if slot is None:
        raise DomainError('NOT_FOUND', '预约时段不存在', 404)
    if not clock.window(date.fromisoformat(slot['business_date'])):
        raise DomainError('INVALID_DATE', '不在可预约日期范围内', 400)
    if not slot['is_active'] or not slot['is_open'] or slot['start_at'] <= clock.stamp():
        raise DomainError('SLOT_UNAVAILABLE', '该器材或时段已停止接受预约')
    if one("SELECT id FROM reservations WHERE user_id=? AND slot_id=? AND status IN ('confirmed','checked_out')", (user['id'], slot_id)):
        raise DomainError('DUPLICATE_RESERVATION', '您已预约该器材的同一时段')
    changed = execute('UPDATE slot_inventory SET reserved_quantity=reserved_quantity+? WHERE id=? AND is_open=1 AND reserved_quantity+?<=capacity', (quantity, slot_id, quantity)).rowcount
    if changed != 1:
        raise DomainError('INSUFFICIENT_CAPACITY', '该时段可预约数量不足')
    try:
        rid = execute('INSERT INTO reservations(reservation_no,user_id,slot_id,quantity,status,created_at) VALUES(?,?,?,?,?,?)',
                      ('TY-' + uuid.uuid4().hex.upper(), user['id'], slot_id, quantity, 'confirmed', clock.stamp())).lastrowid
        execute('INSERT INTO idempotency_requests VALUES(?,?,?,?,?)', (user['id'], key, digest, rid, clock.stamp()))
    except sqlite3.IntegrityError as exc:
        raise DomainError('DUPLICATE_RESERVATION', '预约冲突，请刷新后重试') from exc
    audit('reservation.create', 'reservation', rid, None, {'status': 'confirmed', 'quantity': quantity, 'slot_id': slot_id})
    return _reservation(rid), True


@atomic
def transition(rid, action):
    user = require('student' if action == 'cancel' else 'admin')
    _expire()
    row = _reservation(rid)
    if action == 'cancel' and row['user_id'] != user['id']:
        raise DomainError('NOT_FOUND', '预约不存在', 404)
    targets = {'cancel': ('confirmed', 'cancelled'), 'checkout': ('confirmed', 'checked_out'), 'return': ('checked_out', 'returned')}
    source, target = targets[action]
    if row['status'] == target:
        return row
    if row['status'] != source:
        raise DomainError('INVALID_STATE', '当前预约状态不允许此操作')
    moment = clock.stamp()
    if action == 'cancel':
        if row['start_at'] <= moment:
            raise DomainError('CANCEL_TOO_LATE', '时段已开始，无法取消')
        execute('UPDATE slot_inventory SET reserved_quantity=reserved_quantity-? WHERE id=?', (row['quantity'], row['slot_id']))
        timestamp_field = 'cancelled_at'
    elif action == 'checkout':
        if not row['start_at'] <= moment < row['end_at']:
            raise DomainError('OUTSIDE_PICKUP_WINDOW', '请在预约时段内领取')
        if execute('UPDATE equipment SET checked_out_quantity=checked_out_quantity+? WHERE id=? AND checked_out_quantity+?<=total_quantity', (row['quantity'], row['equipment_id'], row['quantity'])).rowcount != 1:
            raise DomainError('INSUFFICIENT_PHYSICAL', '实物不足，请联系管理员')
        timestamp_field = 'checked_out_at'
    else:
        execute('UPDATE equipment SET checked_out_quantity=checked_out_quantity-? WHERE id=?', (row['quantity'], row['equipment_id']))
        timestamp_field = 'returned_at'
    # timestamp_field is chosen only from the fixed mapping above, never user input.
    execute(f'UPDATE reservations SET status=?,{timestamp_field}=? WHERE id=? AND status=?', (target, moment, rid, source))
    audit('reservation.' + action, 'reservation', rid, {'status': source}, {'status': target})
    return _reservation(rid)


def reservation_detail(rid, admin=False):
    user = require('admin' if admin else 'student')
    expire()
    result = _reservation(rid)
    if not admin and result['user_id'] != user['id']:
        raise DomainError('NOT_FOUND', '预约不存在', 404)
    return result


def pagination(args):
    try:
        page = int(args.get('page', '1'))
        size = min(100, int(args.get('per_page', '20')))
        if page < 1 or size < 1:
            raise ValueError()
    except (ValueError, TypeError):
        raise DomainError('INVALID_PAGINATION', '分页参数不合法', 400)
    return page, size


def reservation_list(args, admin=False):
    user = require('admin' if admin else 'student')
    expire()
    page, size = pagination(args)
    where, params = [], []
    if not admin:
        where.append('r.user_id=?')
        params.append(user['id'])
    if args.get('status'):
        if args['status'] not in STATES:
            raise DomainError('INVALID_INPUT', '未知预约状态', 400)
        where.append('r.status=?')
        params.append(args['status'])
    if admin:
        for key, column in [('date', 's.business_date'), ('equipment_id', 's.equipment_id'), ('student_no', 'u.student_no')]:
            if args.get(key):
                value = args[key]
                if key == 'date':
                    day_value(value, False)
                if key == 'equipment_id':
                    try:
                        value = integer(int(value), 1)
                    except (ValueError, TypeError):
                        raise DomainError('INVALID_INPUT', '器材编号不合法', 400)
                where.append(column + '=?')
                params.append(value)
    clause = ' AND '.join(where) or '1=1'
    join = ' FROM reservations r JOIN slot_inventory s ON s.id=r.slot_id JOIN equipment e ON e.id=s.equipment_id JOIN users u ON u.id=r.user_id '
    total = one('SELECT COUNT(*) AS n' + join + 'WHERE ' + clause, params)['n']
    order = 's.start_at DESC,r.id DESC' if admin else 'r.created_at DESC,r.id DESC'
    rows = all_rows('SELECT r.*,e.name,e.unit,s.business_date,s.slot_code,s.start_at,s.end_at,u.student_no' + join + 'WHERE ' + clause + ' ORDER BY ' + order + ' LIMIT ? OFFSET ?', params + [size, (page-1)*size])
    items = [dict(r) for r in rows]
    for r in items:
        r['overdue'] = r['status'] == 'checked_out' and r['end_at'] <= clock.stamp()
    return {'items': items, 'total': total, 'page': page, 'per_page': size}


def equipment_list(args, admin=False):
    require('admin' if admin else None)
    page, size = pagination(args)
    term = text(args.get('q', ''), 100, False)
    where = '1=1' if admin else 'is_active=1'
    # Treat SQL wildcard characters as literal search text.
    term = term.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
    params = ['%' + term + '%']
    clause = where + " AND name LIKE ? ESCAPE '\\'"
    total = one('SELECT COUNT(*) AS n FROM equipment WHERE ' + clause, params)['n']
    items = [dict(r) for r in all_rows('SELECT * FROM equipment WHERE ' + clause + ' ORDER BY id LIMIT ? OFFSET ?', params + [size, (page-1)*size])]
    return {'items': items, 'page': page, 'per_page': size, 'total': total}


def equipment_detail(eid, admin=False):
    require('admin' if admin else None)
    row = one('SELECT * FROM equipment WHERE id=?', (eid,))
    if row is None or (not admin and not row['is_active']):
        raise DomainError('NOT_FOUND', '器材不存在或已下架', 404)
    return dict(row)


def slots(eid, day, admin=False):
    equipment_detail(eid, admin)
    day = day_value(day)
    expire()
    rows = {r['slot_code']: dict(r) for r in all_rows('SELECT * FROM slot_inventory WHERE equipment_id=? AND business_date=?', (eid, day.isoformat()))}
    result = []
    for code in clock.SLOTS:
        start, end = clock.bounds(day, code)
        r = rows.get(code, {'id': None, 'slot_code': code, 'start_at': start, 'end_at': end, 'capacity': 0, 'reserved_quantity': 0, 'is_open': 0})
        r['slot_id'] = r['id']
        r['available'] = r['capacity'] - r['reserved_quantity']
        r['bookable'] = bool(r['is_open'] and r['start_at'] > clock.stamp() and r['available'] > 0)
        result.append(r)
    return result


@atomic
def save_equipment(data, eid=None):
    require('admin')
    old = equipment_detail(eid, True) if eid else None
    base = dict(old or {'description': '', 'is_active': 1})
    base.update(data)
    name = text(base.get('name'), 100)
    unit = text(base.get('unit'), 20)
    description = text(base.get('description', ''), 2000, False)
    total = integer(base.get('total_quantity'), 0)
    active = flag(data['is_active']) if 'is_active' in data else base['is_active']
    if old:
        if total < old['checked_out_quantity'] or one('SELECT id FROM slot_inventory WHERE equipment_id=? AND end_at>? AND capacity>? LIMIT 1', (eid, clock.stamp(), total)):
            raise DomainError('CAPACITY_CONFLICT', '总量不能低于借出量或未结束时段的配额')
        execute('UPDATE equipment SET name=?,unit=?,description=?,total_quantity=?,is_active=? WHERE id=?', (name, unit, description, total, active, eid))
    else:
        eid = execute('INSERT INTO equipment(name,unit,description,total_quantity,is_active) VALUES(?,?,?,?,?)', (name, unit, description, total, active)).lastrowid
    result = equipment_detail(eid, True)
    audit('equipment.update' if old else 'equipment.create', 'equipment', eid, old, result)
    return result


@atomic
def save_slot(eid, day, code, data):
    require('admin')
    equipment = equipment_detail(eid, True)
    day = day_value(day)
    if code not in clock.SLOTS:
        raise DomainError('INVALID_INPUT', '未知固定时段', 400)
    capacity = integer(data.get('capacity'))
    opened = flag(data.get('is_open'))
    start, end = clock.bounds(day, code)
    if end <= clock.stamp():
        raise DomainError('SLOT_ENDED', '已结束时段不可编辑')
    _expire()
    old = one('SELECT * FROM slot_inventory WHERE equipment_id=? AND business_date=? AND slot_code=?', (eid, day.isoformat(), code))
    if capacity > equipment['total_quantity'] or (old and capacity < old['reserved_quantity']):
        raise DomainError('CAPACITY_CONFLICT', '配额不能高于总量或低于已承诺数量')
    if old:
        sid = old['id']
        execute('UPDATE slot_inventory SET capacity=?,is_open=? WHERE id=?', (capacity, opened, sid))
    else:
        sid = execute('INSERT INTO slot_inventory(equipment_id,business_date,slot_code,start_at,end_at,capacity,is_open) VALUES(?,?,?,?,?,?,?)', (eid, day.isoformat(), code, start, end, capacity, opened)).lastrowid
    result = dict(one('SELECT * FROM slot_inventory WHERE id=?', (sid,)))
    audit('slot.update' if old else 'slot.create', 'slot', sid, dict(old) if old else None, result)
    return result


@atomic
def logout_user():
    user = require()
    execute('UPDATE users SET session_version=session_version+1 WHERE id=?', (user['id'],))
