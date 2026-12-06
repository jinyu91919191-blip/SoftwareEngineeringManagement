from flask import Blueprint, request, render_template, jsonify, redirect, url_for
from app import clock
from app.services import business as service

bp = Blueprint('catalog', __name__)


def html():
    return request.args.get('format') != 'json' and request.accept_mimetypes.best == 'text/html'


@bp.get('/')
def index():
    return redirect(url_for('catalog.equipment'))


@bp.get('/equipment')
def equipment():
    data = service.equipment_list(request.args)
    return render_template('catalog.html', data=data, q=request.args.get('q', '')) if html() else jsonify(data)


@bp.get('/equipment/<int:eid>')
def detail(eid):
    item = service.equipment_detail(eid)
    day = request.args.get('date', clock.business_day().isoformat())
    rows = service.slots(eid, day)
    return render_template('detail.html', item=item, slots=rows, day=day) if html() else jsonify(item=item, slots=rows)


@bp.get('/equipment/<int:eid>/slots')
def slots(eid):
    return jsonify(items=service.slots(eid, request.args.get('date', clock.business_day().isoformat())))
