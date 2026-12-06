from flask import Blueprint, request, render_template, jsonify
from app.services import business as service
from app.catalog import html
from app.errors import DomainError

bp = Blueprint('reservations', __name__)


def json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise DomainError('INVALID_INPUT', '请提供 JSON 对象', 400)
    return data


@bp.post('/reservations')
def create():
    data = json_body()
    result, created = service.create_reservation(data.get('slot_id'), data.get('quantity'), request.headers.get('Idempotency-Key'))
    return jsonify(result), 201 if created else 200


@bp.get('/reservations')
def listing():
    data = service.reservation_list(request.args)
    return render_template('reservations.html', data=data, admin=False) if html() else jsonify(data)


@bp.get('/reservations/<int:rid>')
def detail(rid):
    result = service.reservation_detail(rid)
    return render_template('reservation.html', item=result) if html() else jsonify(result)


@bp.post('/reservations/<int:rid>/cancel')
def cancel(rid):
    return jsonify(service.transition(rid, 'cancel'))
