from datetime import datetime, timedelta
from flask import Blueprint, render_template
from flask_login import login_required
from sqlalchemy import func
from app import db
from app.models import SystemType, SystemInstance, Event, User, Reminder

reports_bp = Blueprint('reports', __name__, url_prefix='/reports')


@reports_bp.route('/')
@login_required
def dashboard():
    now = datetime.utcnow()
    thirty_days_ago = now - timedelta(days=30)
    twelve_months_ago = now - timedelta(days=365)
    
    stats = {
        'total_system_types': SystemType.query.count(),
        'total_systems': SystemInstance.query.count(),
        'total_events': Event.query.count(),
        'total_users': User.query.count(),
    }
    
    systems_by_type = db.session.query(
        SystemType.name, func.count(SystemInstance.id)
    ).outerjoin(SystemInstance).group_by(SystemType.id).all()
    
    systems_by_status = db.session.query(
        SystemInstance.status, func.count(SystemInstance.id)
    ).group_by(SystemInstance.status).all()
    
    events_by_day = db.session.query(
        func.date(Event.timestamp), func.count(Event.id)
    ).filter(Event.timestamp >= thirty_days_ago).group_by(
        func.date(Event.timestamp)
    ).order_by(func.date(Event.timestamp)).all()
    
    events_by_user = db.session.query(
        User.username, func.count(Event.id)
    ).join(Event, Event.created_by_user_id == User.id).group_by(User.id).all()
    
    recent_events = Event.query.order_by(Event.timestamp.desc()).limit(10).all()
    
    upcoming_reminders = Reminder.query.filter(
        Reminder.is_completed == False, Reminder.due_date >= now
    ).order_by(Reminder.due_date.asc()).limit(5).all()
    
    overdue_reminders = Reminder.query.filter(
        Reminder.is_completed == False, Reminder.due_date < now
    ).order_by(Reminder.due_date.asc()).all()
    
    systems_by_month = db.session.query(
        func.strftime('%Y-%m', SystemInstance.created_at), func.count(SystemInstance.id)
    ).filter(SystemInstance.created_at >= twelve_months_ago).group_by(
        func.strftime('%Y-%m', SystemInstance.created_at)
    ).order_by(func.strftime('%Y-%m', SystemInstance.created_at)).all()
    
    return render_template('reports/dashboard.html',
                          stats=stats,
                          systems_by_type=systems_by_type,
                          systems_by_status=systems_by_status,
                          events_by_day=events_by_day,
                          events_by_user=events_by_user,
                          recent_events=recent_events,
                          upcoming_reminders=upcoming_reminders,
                          overdue_reminders=overdue_reminders,
                          systems_by_month=systems_by_month)
