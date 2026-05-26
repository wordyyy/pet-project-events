import os
from functools import wraps

from authlib.integrations.flask_client import OAuth
from authlib.integrations.base_client.errors import OAuthError
from flask import Blueprint, redirect, url_for, session, render_template, flash

from .db import Session as DbSession
from .models import User

oauth = OAuth()
auth_bp = Blueprint('auth', __name__)


def init_oauth(app):
    '''Регистрируем Google как OAuth-провайдер для Flask-приложения.'''
    oauth.init_app(app)
    oauth.register(
        name='google',
        client_id=os.getenv('GOOGLE_CLIENT_ID'),
        client_secret=os.getenv('GOOGLE_CLIENT_SECRET'),
        server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
        client_kwargs={'scope': 'openid email profile'},
    )


def current_user():
    user_id = session.get('user_id')
    if not user_id:
        return None
    with DbSession() as s:
        return s.get(User, user_id)


def login_required(view):
    '''Декоратор: требует валидную сессию, иначе редирект на /login.'''
    @wraps(view)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('auth.login'))
        if current_user() is None:
            # Юзер удалён из БД, но кука осталась — чистим сессию
            session.clear()
            return redirect(url_for('auth.login'))
        return view(*args, **kwargs)
    return wrapper


@auth_bp.route('/login')
def login():
    return render_template('login.html')


@auth_bp.route('/auth/google')
def google_login():
    redirect_uri = url_for('auth.callback', _external=True)
    # prompt='consent' заставляет Google всегда показывать выбор аккаунта и экран разрешений,
    # даже если юзер уже логинился раньше — удобно для демонстрации полного флоу
    return oauth.google.authorize_redirect(redirect_uri, prompt='consent')


@auth_bp.route('/auth/callback')
def callback():
    try:
        token = oauth.google.authorize_access_token()
    except OAuthError as e:
        print(f'[ОШИБКА] OAuth callback: {e}')
        flash('Вход через Google отменён или не удался.', 'error')
        return redirect(url_for('auth.login'))

    userinfo = token.get('userinfo')
    if not userinfo:
        flash('Не удалось получить данные профиля Google.', 'error')
        return redirect(url_for('auth.login'))

    with DbSession() as s:
        user = s.query(User).filter_by(google_id=userinfo['sub']).first()
        if not user:
            user = User(
                google_id=userinfo['sub'],
                email=userinfo['email'],
                name=userinfo.get('name', ''),
            )
            s.add(user)
            s.commit()
            s.refresh(user)
        session['user_id'] = user.id

    return redirect(url_for('index'))


@auth_bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.login'))
