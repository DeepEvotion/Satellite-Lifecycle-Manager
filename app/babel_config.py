from flask import request, session
from flask_babel import Babel


def configure_babel(app):
    """Настройка Babel для мультиязычности"""
    # Поддерживаемые языки
    app.config['LANGUAGES'] = {
        'en': 'English',
        'ru': 'Русский',
        'zh': '中文',
        'es': 'Español',
        'fr': 'Français'
    }
    
    app.config['BABEL_DEFAULT_LOCALE'] = 'ru'
    app.config['BABEL_DEFAULT_TIMEZONE'] = 'UTC'
    
    babel = Babel(app)
    
    def get_locale():
        # 1. Если язык выбран пользователем, используем его
        if 'language' in session:
            return session['language']
        
        # 2. Если пользователь авторизован, используем его предпочтения
        from flask_login import current_user
        if current_user.is_authenticated and hasattr(current_user, 'language'):
            return current_user.language
        
        # 3. Определяем по заголовкам браузера
        return request.accept_languages.best_match(app.config['LANGUAGES'].keys()) or 'ru'
    
    # Регистрируем функцию выбора локали
    babel.locale_selector_func = get_locale
    
    return babel