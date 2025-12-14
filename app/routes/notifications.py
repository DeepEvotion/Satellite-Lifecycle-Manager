from flask import Blueprint, render_template, jsonify, request, abort
from flask_login import login_required, current_user
from app import db
from app.models import Notification

notifications_bp = Blueprint('notifications', __name__, url_prefix='/notifications')


@notifications_bp.route('/')
@login_required
def list_notifications():
    """Список всех уведомлений пользователя"""
    notifications = Notification.query.filter_by(
        user_id=current_user.id
    ).order_by(Notification.created_at.desc()).all()
    
    return render_template('notifications/list.html', notifications=notifications)


@notifications_bp.route('/unread-count')
@login_required
def unread_count():
    """Количество непрочитанных уведомлений"""
    count = Notification.query.filter_by(
        user_id=current_user.id,
        is_read=False
    ).count()
    return jsonify({'count': count})


@notifications_bp.route('/<int:id>/mark-read', methods=['POST'])
@login_required
def mark_read(id):
    """Отметить уведомление как прочитанное"""
    notification = Notification.query.get_or_404(id)
    
    if notification.user_id != current_user.id:
        abort(403)
    
    notification.is_read = True
    db.session.commit()
    
    return jsonify({'success': True})


@notifications_bp.route('/mark-all-read', methods=['POST'])
@login_required
def mark_all_read():
    """Отметить все уведомления как прочитанные"""
    Notification.query.filter_by(
        user_id=current_user.id,
        is_read=False
    ).update({'is_read': True})
    db.session.commit()
    
    return jsonify({'success': True})


@notifications_bp.route('/<int:id>/delete', methods=['POST'])
@login_required
def delete_notification(id):
    """Удалить уведомление"""
    notification = Notification.query.get_or_404(id)
    
    if notification.user_id != current_user.id:
        abort(403)
    
    db.session.delete(notification)
    db.session.commit()
    
    return jsonify({'success': True})
