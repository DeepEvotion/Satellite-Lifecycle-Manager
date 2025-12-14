from datetime import datetime
from flask import Blueprint, render_template
from flask_login import login_required
from app.models import SystemType, SystemInstance, Event, User, Reminder

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
@login_required
def index():
    now = datetime.utcnow()
    stats = {
        'types': SystemType.query.count(),
        'systems': SystemInstance.query.count(),
        'events': Event.query.count(),
        'users': User.query.count()
    }
    recent_systems = SystemInstance.query.order_by(SystemInstance.created_at.desc()).limit(5).all()
    recent_events = Event.query.order_by(Event.timestamp.desc()).limit(5).all()
    upcoming_reminders = Reminder.query.filter(
        Reminder.is_completed == False,
        Reminder.due_date >= now
    ).order_by(Reminder.due_date.asc()).limit(5).all()
    
    return render_template('index.html', 
                          stats=stats, 
                          recent_systems=recent_systems,
                          recent_events=recent_events,
                          upcoming_reminders=upcoming_reminders)
