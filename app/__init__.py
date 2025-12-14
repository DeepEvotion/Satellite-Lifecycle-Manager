from flask import Flask, render_template, request
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from flask_socketio import SocketIO
from flask_migrate import Migrate
from flask_caching import Cache
from flask_mail import Mail
import logging
from logging.handlers import RotatingFileHandler
import os

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()
socketio = SocketIO()
migrate = Migrate()
cache = Cache()
mail = Mail()


def create_app():
    app = Flask(__name__)
    
    from app.config import config
    app.config['SECRET_KEY'] = config.SECRET_KEY
    app.config['SQLALCHEMY_DATABASE_URI'] = config.SQLALCHEMY_DATABASE_URI
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = config.SQLALCHEMY_TRACK_MODIFICATIONS
    
    # Настройка логирования
    if not app.debug:
        if not os.path.exists('logs'):
            os.mkdir('logs')
        file_handler = RotatingFileHandler('logs/satellite_lifecycle.log',
                                          maxBytes=10240000, backupCount=10)
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
        ))
        file_handler.setLevel(logging.INFO)
        app.logger.addHandler(file_handler)
        app.logger.setLevel(logging.INFO)
        app.logger.info('Satellite Lifecycle startup')
    
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    socketio.init_app(app, cors_allowed_origins="*")
    migrate.init_app(app, db)
    
    # Настройка мультиязычности
    from app.babel_config import configure_babel
    configure_babel(app)
    
    # Настройка кэширования
    cache_config = {
        'CACHE_TYPE': 'SimpleCache',
        'CACHE_DEFAULT_TIMEOUT': 300
    }
    app.config.update(cache_config)
    cache.init_app(app)
    
    # Настройка email
    mail_config = {
        'MAIL_SERVER': 'smtp.gmail.com',
        'MAIL_PORT': 587,
        'MAIL_USE_TLS': True,
        'MAIL_USERNAME': 'your-email@gmail.com',  # Настроить в config.json
        'MAIL_PASSWORD': 'your-password',  # Настроить в config.json
        'MAIL_DEFAULT_SENDER': 'your-email@gmail.com'
    }
    app.config.update(mail_config)
    mail.init_app(app)
    
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Пожалуйста, войдите в систему.'
    
    from app.routes.auth import auth_bp
    from app.routes.main import main_bp
    from app.routes.system_types import system_types_bp
    from app.routes.systems import systems_bp
    from app.routes.events import events_bp
    from app.routes.export import export_bp
    from app.routes.attachments import attachments_bp
    from app.routes.reminders import reminders_bp
    from app.routes.reports import reports_bp
    from app.routes.import_data import import_bp
    from app.routes.api import api_bp
    from app.routes.notifications import notifications_bp
    from app.routes.wiki import wiki_bp
    from app.routes.comments import comments_bp
    from app.routes.audit import audit_bp
    from app.routes.search import search_bp
    from app.routes.ml import ml_bp
    from app.routes.api_v1 import api_v1_bp
    from app.routes.kanban import kanban_bp
    from app.routes.calendar import calendar_bp
    from app.routes.access import access_bp
    from app.routes.templates import templates_bp
    from app.routes.favorites import favorites_bp
    from app.routes.tags import tags_bp
    from app.routes.analytics import analytics_bp
    from app.routes.language import language_bp
    from app.routes.snapshots import snapshots_bp
    from app.routes.workflow import workflow_bp
    from app.routes.bulk_operations import bulk_bp
    from app.routes.compare import compare_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(system_types_bp)
    app.register_blueprint(systems_bp)
    app.register_blueprint(events_bp)
    app.register_blueprint(export_bp)
    app.register_blueprint(attachments_bp)
    app.register_blueprint(reminders_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(import_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(notifications_bp)
    app.register_blueprint(wiki_bp)
    app.register_blueprint(comments_bp)
    app.register_blueprint(audit_bp)
    app.register_blueprint(search_bp)
    app.register_blueprint(ml_bp)
    app.register_blueprint(api_v1_bp)
    app.register_blueprint(kanban_bp)
    app.register_blueprint(calendar_bp)
    app.register_blueprint(access_bp)
    app.register_blueprint(templates_bp)
    app.register_blueprint(favorites_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(language_bp)
    app.register_blueprint(tags_bp)
    app.register_blueprint(snapshots_bp)
    app.register_blueprint(workflow_bp)
    app.register_blueprint(bulk_bp)
    app.register_blueprint(compare_bp)
    
    # Регистрация WebSocket событий
    from app.sockets import events as socket_events
    
    with app.app_context():
        from app import models
        db.create_all()
        models.init_default_users()
    
    @app.context_processor
    def inject_overdue_count():
        from flask_login import current_user
        from datetime import datetime
        if current_user.is_authenticated:
            from app.models import Reminder
            count = Reminder.query.filter(
                Reminder.is_completed == False,
                Reminder.due_date < datetime.utcnow()
            ).count()
            return {'overdue_count': count}
        return {'overdue_count': 0}
    
    @app.errorhandler(403)
    def forbidden(e):
        app.logger.warning(f'403 error: {request.url}')
        return render_template('errors/403.html'), 403
    
    @app.errorhandler(404)
    def not_found(e):
        app.logger.warning(f'404 error: {request.url}')
        return render_template('errors/404.html'), 404
    
    @app.errorhandler(500)
    def internal_error(e):
        app.logger.error(f'500 error: {str(e)}', exc_info=True)
        db.session.rollback()
        return render_template('errors/500.html'), 500
    
    @app.errorhandler(Exception)
    def handle_exception(e):
        app.logger.error(f'Unhandled exception: {str(e)}', exc_info=True)
        db.session.rollback()
        return render_template('errors/500.html'), 500
    
    return app
