from flask import Blueprint, request, jsonify, render_template
from app import clock
from app.catalog import html
from app.reservations import json_body
from app.services import business as service

bp = Blueprint('admin', __name__)


@bp.get('/admin')
def dashboard():
    service.require('admin')
    data = service.equipment_list(request.args, True)
    return render_template('admin.html', data=data)


@bp.post('/admin/equipment')
def create_equipment():
    return jsonify(service.save_equipment(json_body())), 201


@bp.patch('/admin/equipment/<int:eid>')
def update_equipment(eid):
    return jsonify(service.save_equipment(json_body(), eid))


@bp.get('/admin/equipment/<int:eid>')
def edit(eid):
    item = service.equipment_detail(eid, True)
    day = request.args.get('date', clock.business_day().isoformat())
    rows = service.slots(eid, day, True)
    return render_template('edit.html', item=item, slots=rows, day=day) if html() else jsonify(item=item, slots=rows)


@bp.put('/admin/equipment/<int:eid>/slots/<day>/<code>')
def update_slot(eid, day, code):
    return jsonify(service.save_slot(eid, day, code, json_body()))


@bp.get('/admin/reservations')
def reservations():
    data = service.reservation_list(request.args, True)
    return render_template('reservations.html', data=data, admin=True) if html() else jsonify(data)


@bp.post('/admin/reservations/<int:rid>/checkout')
def checkout(rid):
    return jsonify(service.transition(rid, 'checkout'))


@bp.post('/admin/reservations/<int:rid>/return')
def return_item(rid):
    return jsonify(service.transition(rid, 'return'))
