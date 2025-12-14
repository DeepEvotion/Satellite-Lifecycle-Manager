from datetime import datetime
from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from app import db
from app.models import Reminder, SystemInstance
from app.routes.auth import role_required

reminders_bp = Blueprint('reminders', __name__, url_prefix='/reminders')

REMINDER_TYPES = {
    'check': 'Проверка',
    'calibration': 'Калибровка',
    'maintenance': 'Техобслуживание',
    'inspection': 'Осмотр',
    'other': 'Другое'
}


@reminders_bp.route('/')
@login_required
def list_reminders():
    filter_type = request.args.get('type', 'upcoming')
    now = datetime.utcnow()
    
    query = Reminder.query
    if filter_type == 'upcoming':
        query = query.filter(Reminder.is_completed == False, Reminder.due_date >= now)
    elif filter_type == 'overdue':
        query = query.filter(Reminder.is_completed == False, Reminder.due_date < now)
    elif filter_type == 'completed':
        query = query.filter(Reminder.is_completed == True)
    
    reminders = query.order_by(Reminder.due_date.asc()).all()
    
    upcoming_count = Reminder.query.filter(Reminder.is_completed == False, Reminder.due_date >= now).count()
    overdue_count = Reminder.query.filter(Reminder.is_completed == False, Reminder.due_date < now).count()
    
    return render_template('reminders/list.html', 
                          reminders=reminders, 
                          filter_type=filter_type,
                          reminder_types=REMINDER_TYPES,
                          upcoming_count=upcoming_count,
                          overdue_count=overdue_count,
                          now=now)


@reminders_bp.route('/system/<int:system_id>/new', methods=['GET', 'POST'])
@role_required(['admin', 'senior_engineer'])
def new_reminder(system_id):
    system = SystemInstance.query.get_or_404(system_id)
    
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        due_date_str = request.form.get('due_date')
        reminder_type = request.form.get('reminder_type', 'other')
        
        try:
            due_date = datetime.strptime(due_date_str, '%Y-%m-%dT%H:%M')
        except ValueError:
            try:
                due_date = datetime.strptime(due_date_str, '%Y-%m-%d')
            except ValueError:
                flash('Неверный формат даты', 'error')
                return render_template('reminders/new.html', system=system, reminder_types=REMINDER_TYPES)
        
        reminder = Reminder(
            system_instance_id=system_id,
            title=title,
            description=description,
            due_date=due_date,
            reminder_type=reminder_type,
            created_by_user_id=current_user.id
        )
        db.session.add(reminder)
        db.session.commit()
        
        flash('Напоминание создано', 'success')
        return redirect(url_for('systems.view_system', id=system_id))
    
    return render_template('reminders/new.html', system=system, reminder_types=REMINDER_TYPES)


@reminders_bp.route('/<int:reminder_id>/complete', methods=['POST'])
@login_required
def complete_reminder(reminder_id):
    reminder = Reminder.query.get_or_404(reminder_id)
    reminder.is_completed = True
    reminder.completed_at = datetime.utcnow()
    reminder.completed_by_user_id = current_user.id
    db.session.commit()
    
    flash('Напоминание отмечено как выполненное', 'success')
    return redirect(request.args.get('next', url_for('reminders.list_reminders')))


@reminders_bp.route('/<int:reminder_id>/delete', methods=['POST'])
@role_required(['admin', 'senior_engineer'])
def delete_reminder(reminder_id):
    reminder = Reminder.query.get_or_404(reminder_id)
    system_id = reminder.system_instance_id
    db.session.delete(reminder)
    db.session.commit()
    
    flash('Напоминание удалено', 'success')
    return redirect(url_for('systems.view_system', id=system_id))
