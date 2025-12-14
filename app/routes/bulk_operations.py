"""Маршруты для массовых операций"""
from flask import Blueprint, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import SystemInstance, Event
from datetime import datetime

bulk_bp = Blueprint('bulk', __name__, url_prefix='/bulk')


@bulk_bp.route('/change-status', methods=['POST'])
@login_required
def bulk_change_status():
    """Массовое изменение статусов"""
    if not current_user.can_manage_systems():
        flash('Недостаточно прав', 'danger')
        return redirect(url_for('systems.list_systems'))
    
    system_ids = request.form.getlist('system_ids[]')
    new_status = request.form.get('new_status')
    
    if not system_ids or not new_status:
        flash('Выберите системы и статус', 'danger')
        return redirect(url_for('systems.list_systems'))
    
    count = 0
    for system_id in system_ids:
        system = SystemInstance.query.get(system_id)
        if system:
            system.status = new_status
            count += 1
    
    db.session.commit()
    flash(f'Статус изменен для {count} систем', 'success')
    return redirect(url_for('systems.list_systems'))


@bulk_bp.route('/add-event', methods=['POST'])
@login_required
def bulk_add_event():
    """Массовое добавление событий"""
    if not current_user.can_add_events():
        flash('Недостаточно прав', 'danger')
        return redirect(url_for('systems.list_systems'))
    
    system_ids = request.form.getlist('system_ids[]')
    event_type = request.form.get('event_type')
    description = request.form.get('description')
    
    if not system_ids or not event_type or not description:
        flash('Заполните все поля', 'danger')
        return redirect(url_for('systems.list_systems'))
    
    count = 0
    for system_id in system_ids:
        system = SystemInstance.query.get(system_id)
        if system:
            event = Event(
                system_instance_id=system.id,
                event_type=event_type,
                description=description,
                created_by_user_id=current_user.id
            )
            db.session.add(event)
            count += 1
    
    db.session.commit()
    flash(f'Событие добавлено для {count} систем', 'success')
    return redirect(url_for('systems.list_systems'))


@bulk_bp.route('/delete', methods=['POST'])
@login_required
def bulk_delete():
    """Массовое удаление"""
    if not current_user.has_role('admin'):
        flash('Недостаточно прав', 'danger')
        return redirect(url_for('systems.list_systems'))
    
    system_ids = request.form.getlist('system_ids[]')
    
    if not system_ids:
        flash('Выберите системы', 'danger')
        return redirect(url_for('systems.list_systems'))
    
    count = 0
    for system_id in system_ids:
        system = SystemInstance.query.get(system_id)
        if system:
            db.session.delete(system)
            count += 1
    
    db.session.commit()
    flash(f'Удалено {count} систем', 'success')
    return redirect(url_for('systems.list_systems'))


@bulk_bp.route('/export', methods=['POST'])
@login_required
def bulk_export():
    """Массовый экспорт"""
    system_ids = request.form.getlist('system_ids[]')
    
    if not system_ids:
        flash('Выберите системы', 'danger')
        return redirect(url_for('systems.list_systems'))
    
    # Перенаправить на экспорт с выбранными ID
    ids_str = ','.join(system_ids)
    return redirect(url_for('export.export_systems', ids=ids_str))


@bulk_bp.route('/api/select-all', methods=['POST'])
@login_required
def api_select_all():
    """API: получить все ID систем по фильтру"""
    filters = request.json or {}
    
    query = SystemInstance.query
    
    # Применить фильтры
    if filters.get('system_type_id'):
        query = query.filter_by(system_type_id=filters['system_type_id'])
    
    if filters.get('status'):
        query = query.filter_by(status=filters['status'])
    
    systems = query.all()
    system_ids = [s.id for s in systems]
    
    return jsonify({'system_ids': system_ids, 'count': len(system_ids)})
