from flask import Blueprint, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import SystemInstance, Event

events_bp = Blueprint('events', __name__)


@events_bp.route('/systems/<int:system_id>/events', methods=['POST'])
@login_required
def add_event(system_id):
    if not current_user.can_add_events():
        flash('У вас нет прав для добавления событий', 'error')
        return redirect(url_for('systems.view_system', id=system_id))
    
    system = SystemInstance.query.get_or_404(system_id)
    description = request.form.get('description', '').strip()
    
    if not description:
        flash('Описание события не может быть пустым', 'error')
        return redirect(url_for('systems.view_system', id=system_id))
    
    event = Event(system_instance_id=system.id, created_by_user_id=current_user.id, description=description)
    db.session.add(event)
    db.session.commit()
    
    flash('Событие успешно добавлено', 'success')
    return redirect(url_for('systems.view_system', id=system_id))
