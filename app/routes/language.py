from flask import Blueprint, request, redirect, url_for, session, flash
from flask_login import login_required, current_user
from flask_babel import gettext as _
from app import db

language_bp = Blueprint('language', __name__, url_prefix='/language')


@language_bp.route('/set/<language>')
def set_language(language):
    """Установить язык интерфейса"""
    from flask import current_app
    
    # Проверяем, поддерживается ли язык
    if language not in current_app.config.get('LANGUAGES', {}):
        flash(_('Язык не поддерживается'), 'error')
        return redirect(request.referrer or url_for('main.index'))
    
    # Сохраняем в сессии
    session['language'] = language
    
    # Если пользователь авторизован, сохраняем в профиле
    if current_user.is_authenticated:
        current_user.language = language
        db.session.commit()
    
    flash(_('Язык изменен на %(language)s', language=current_app.config['LANGUAGES'][language]), 'success')
    return redirect(request.referrer or url_for('main.index'))


@language_bp.route('/preferences')
@login_required
def preferences():
    """Настройки языка и локализации"""
    from flask import render_template, current_app
    
    return render_template('language/preferences.html',
                         languages=current_app.config.get('LANGUAGES', {}),
                         current_language=session.get('language', 'ru'))