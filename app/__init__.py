import hmac
import os
import secrets
import uuid
from pathlib import Path
from flask import Flask, g, session, request, jsonify, render_template, redirect, url_for
from werkzeug.exceptions import HTTPException
from urllib.parse import urlencode
from app.errors import DomainError
from app.repositories.db import close_db, one


def create_app(config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get('SPORTS_SECRET_KEY'),
        DATABASE=os.environ.get('SPORTS_DATABASE', str(Path(app.instance_path) / 'sports.sqlite3')),
        DB_TIMEOUT_MS=3000, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax',
        SESSION_COOKIE_SECURE=os.environ.get('SPORTS_HTTPS') == '1', MAX_CONTENT_LENGTH=65536,
    )
    if config:
        app.config.update(config)
    if not app.config['SECRET_KEY'] or len(app.config['SECRET_KEY']) < 32:
        raise RuntimeError('SPORTS_SECRET_KEY 必须设置为至少 32 字符的随机密钥；见 README。')
    Path(app.config['DATABASE']).parent.mkdir(parents=True, exist_ok=True)
    app.teardown_appcontext(close_db)

    @app.before_request
    def load_identity():
        g.request_id = uuid.uuid4().hex
        g.user = None
        if session.get('user_id'):
            user = one('SELECT * FROM users WHERE id=?', (session['user_id'],))
            if user and user['session_version'] == session.get('session_version'):
                g.user = user
            else:
                session.clear()
        if 'csrf_token' not in session:
            session['csrf_token'] = secrets.token_hex(32)
        if request.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
            token = request.headers.get('X-CSRF-Token') or request.form.get('csrf_token', '')
            if not hmac.compare_digest(str(token).encode('utf-8'), session['csrf_token'].encode('utf-8')):
                raise DomainError('CSRF_REJECTED', '页面已失效，请刷新后重试', 403)

    @app.after_request
    def headers(response):
        response.headers['X-Request-ID'] = getattr(g, 'request_id', '')
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['Cache-Control'] = 'no-store'
        response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; frame-ancestors 'none'"
        return response

    @app.errorhandler(DomainError)
    def domain_error(exc):
        if request.accept_mimetypes.best == 'text/html' and request.method == 'GET':
            if exc.status == 401:
                return redirect(url_for('auth.login'))
            return render_template('error.html', message=exc.message), exc.status
        return jsonify(error={'code': exc.code, 'message': exc.message}, request_id=getattr(g, 'request_id', '')), exc.status

    @app.errorhandler(HTTPException)
    def http_error(exc):
        return jsonify(error={'code': 'HTTP_' + str(exc.code), 'message': '请求无法处理'}, request_id=getattr(g, 'request_id', '')), exc.code

    @app.errorhandler(Exception)
    def unexpected_error(exc):
        if app.testing:
            raise exc
        app.logger.error('request failed: %s', getattr(g, 'request_id', ''), exc_info=True)
        return jsonify(error={'code': 'INTERNAL_ERROR', 'message': '服务异常，请稍后重试'}, request_id=getattr(g, 'request_id', '')), 500

    @app.context_processor
    def context():
        from app import clock
        return {'current_user': g.user, 'csrf_token': session.get('csrf_token', ''),
                'pagination_url': lambda page: request.path + '?' + urlencode(dict(request.args, page=page)),
                'today': clock.business_day(), 'status_names': {'confirmed': '已确认', 'cancelled': '已取消', 'checked_out': '已领取', 'returned': '已归还', 'no_show': '未领取'}}

    from app.auth import bp as auth
    from app.catalog import bp as catalog
    from app.reservations import bp as reservations
    from app.admin import bp as admin
    for blueprint in (auth, catalog, reservations, admin):
        app.register_blueprint(blueprint)
    from app.cli import register_cli
    register_cli(app)
    return app
