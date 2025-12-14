from flask import Blueprint, render_template, request, send_file
from flask_login import login_required
from app import db
from app.models import AuditLog, User
from app.routes.auth import role_required
from datetime import datetime
import csv
import io

audit_bp = Blueprint('audit', __name__, url_prefix='/audit')


@audit_bp.route('/')
@role_required('admin')
def list_logs():
    """Список логов аудита"""
    page = request.args.get('page', 1, type=int)
    per_page = 50
    
    query = AuditLog.query
    
    # Фильтры
    user_id = request.args.get('user_id', type=int)
    if user_id:
        query = query.filter_by(user_id=user_id)
    
    action = request.args.get('action')
    if action:
        query = query.filter_by(action=action)
    
    resource_type = request.args.get('resource_type')
    if resource_type:
        query = query.filter_by(resource_type=resource_type)
    
    date_from = request.args.get('date_from')
    if date_from:
        query = query.filter(AuditLog.timestamp >= date_from)
    
    date_to = request.args.get('date_to')
    if date_to:
        query = query.filter(AuditLog.timestamp <= date_to)
    
    pagination = query.order_by(AuditLog.timestamp.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    users = User.query.all()
    actions = db.session.query(AuditLog.action).distinct().all()
    
    return render_template('audit/list.html',
                          pagination=pagination,
                          users=users,
                          actions=[a[0] for a in actions])


@audit_bp.route('/export')
@role_required('admin')
def export_logs():
    """Экспорт аудит-лога в CSV"""
    logs = AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(10000).all()
    
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Timestamp', 'User', 'Action', 'Resource', 'IP', 'Success'])
    
    for log in logs:
        writer.writerow([
            log.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            log.user.username if log.user else 'Anonymous',
            log.action,
            f'{log.resource_type}:{log.resource_id}' if log.resource_type else '',
            log.ip_address,
            'Yes' if log.success else 'No'
        ])
    
    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'audit_log_{datetime.utcnow().strftime("%Y%m%d")}.csv'
    )
