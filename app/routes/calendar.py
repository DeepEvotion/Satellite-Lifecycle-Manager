"""
Календарь событий и напоминаний
"""
from flask import Blueprint, render_template, jsonify
from flask_login import login_required, current_user
from app.models import Event, Reminder, SystemInstance
from datetime import datetime, timedelta

calendar_bp = Blueprint('calendar', __name__, url_prefix='/calendar')


@calendar_bp.route('/')
@login_required
def view():
    """Календарь событий"""
    return render_template('calendar/view.html')


@calendar_bp.route('/events')
@login_required
def get_events():
    """API для получения событий календаря"""
    start = request.args.get('start')
    end = request.args.get('end')
    
    events_list = []
    
    # События систем
    events = Event.query.all()
    for event in events:
        events_list.append({
            'title': f'{event.system_instance.serial_number}: {event.description[:50]}',
            'start': event.timestamp.isoformat(),
            'url': f'/systems/{event.system_instance_id}',
            'color': '#007bff'
        })
    
    # Напоминания
    reminders = Reminder.query.filter_by(is_completed=False).all()
    for reminder in reminders:
        events_list.append({
            'title': f'⏰ {reminder.title}',
            'start': reminder.due_date.isoformat(),
            'url': '/reminders',
            'color': '#ffc107' if reminder.due_date < datetime.utcnow() else '#28a745'
        })
    
    return jsonify(events_list)
