import secrets
from flask import Blueprint, request, session, render_template, redirect, url_for, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
from app.repositories.db import one
from app.services.business import logout_user
from app.errors import DomainError

bp = Blueprint('auth', __name__)
DUMMY_HASH = generate_password_hash(secrets.token_hex(32))


@bp.route('/auth/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        if request.args.get('format') == 'json':
            return jsonify(csrf_token=session['csrf_token'])
        return render_template('login.html')
    data = request.get_json(silent=True) if request.is_json else request.form
    if not data or not isinstance(data, dict) and request.is_json:
        raise DomainError('INVALID_INPUT', '请输入账号和密码', 400)
    account, password = data.get('student_no'), data.get('password')
    if not isinstance(account, str) or not isinstance(password, str) or len(password) > 256:
        raise DomainError('LOGIN_FAILED', '账号或密码错误', 401)
    user = one('SELECT * FROM users WHERE student_no=?', (account,))
    verified = check_password_hash(user['password_hash'] if user else DUMMY_HASH, password)
    if not user or not verified:
        raise DomainError('LOGIN_FAILED', '账号或密码错误', 401)
    session.clear()
    session.update(user_id=user['id'], session_version=user['session_version'], csrf_token=secrets.token_hex(32))
    if request.is_json:
        return jsonify(role=user['role'], student_no=user['student_no'], csrf_token=session['csrf_token'])
    return redirect(url_for('catalog.index'))


@bp.post('/auth/logout')
def logout():
    logout_user()
    session.clear()
    if request.is_json:
        return jsonify(ok=True)
    return redirect(url_for('auth.login'))
