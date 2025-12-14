from flask import request, current_app
from flask_login import current_user
from app import db
from app.models import AuditLog
from functools import wraps
import json


def log_action(action, resource_type=None, resource_id=None, details=None,
               user_id=None, success=True):
    """Записать действие в аудит-лог"""
    try:
        log = AuditLog(
            user_id=user_id or (current_user.id if current_user.is_authenticated else None),
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=json.dumps(details, ensure_ascii=False) if details else None,
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent', '')[:500],
            success=success
        )
        db.session.add(log)
        db.session.commit()
        
        current_app.logger.info(f'Audit: {action} by user {user_id} - {success}')
    except Exception as e:
        current_app.logger.error(f'Failed to log audit action: {str(e)}')


def audit_action(action, resource_type=None):
    """Декоратор для автоматического логирования действий"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            resource_id = kwargs.get('id')
            
            try:
                result = f(*args, **kwargs)
                log_action(
                    action=action,
                    resource_type=resource_type,
                    resource_id=resource_id,
                    user_id=current_user.id if current_user.is_authenticated else None,
                    success=True
                )
                return result
            except Exception as e:
                log_action(
                    action=action,
                    resource_type=resource_type,
                    resource_id=resource_id,
                    details={'error': str(e)},
                    user_id=current_user.id if current_user.is_authenticated else None,
                    success=False
                )
                raise
        return decorated_function
    return decorator
