from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user, login_user, logout_user
from sqlalchemy import func
from app import db
from app.models import (User, SystemType, SystemParameter, SystemInstance, 
                        ParameterValue, Event, ParameterChangeLog, Reminder, Attachment)
from app.routes.auth import role_required

api_bp = Blueprint('api', __name__, url_prefix='/api')


@api_bp.route('/auth/login', methods=['POST'])
def api_login():
    data = request.get_json()
    user = User.query.filter_by(username=data.get('username')).first()
    if user and user.check_password(data.get('password')):
        login_user(user)
        return jsonify({'success': True, 'user': {'id': user.id, 'username': user.username, 'role': user.role}})
    return jsonify({'success': False, 'error': 'Неверные данные'}), 401


@api_bp.route('/auth/logout', methods=['POST'])
@login_required
def api_logout():
    logout_user()
    return jsonify({'success': True})


@api_bp.route('/auth/me')
def api_me():
    if current_user.is_authenticated:
        return jsonify({'authenticated': True, 'user': {'id': current_user.id, 'username': current_user.username, 'role': current_user.role}})
    return jsonify({'authenticated': False})


@api_bp.route('/stats')
@login_required
def api_stats():
    now = datetime.utcnow()
    return jsonify({
        'system_types': SystemType.query.count(),
        'systems': SystemInstance.query.count(),
        'events': Event.query.count(),
        'users': User.query.count(),
        'overdue_reminders': Reminder.query.filter(Reminder.is_completed == False, Reminder.due_date < now).count()
    })


@api_bp.route('/system-types')
@login_required
def api_system_types():
    types = SystemType.query.order_by(SystemType.name).all()
    return jsonify([{
        'id': t.id, 'name': t.name, 'description': t.description,
        'parameters_count': t.parameters.count(), 'instances_count': t.instances.count(),
        'created_at': t.created_at.isoformat() if t.created_at else None
    } for t in types])


@api_bp.route('/system-types', methods=['POST'])
@role_required(['admin', 'senior_engineer'])
def api_create_system_type():
    data = request.get_json()
    if SystemType.query.filter_by(name=data['name']).first():
        return jsonify({'error': 'Название уже существует'}), 400
    
    st = SystemType(name=data['name'], description=data.get('description', ''))
    db.session.add(st)
    db.session.flush()
    
    for p in data.get('parameters', []):
        if p.get('name'):
            db.session.add(SystemParameter(system_type_id=st.id, name=p['name'], data_type=p.get('data_type', 'string')))
    
    db.session.commit()
    return jsonify({'id': st.id, 'success': True})


@api_bp.route('/system-types/<int:id>')
@login_required
def api_system_type(id):
    t = SystemType.query.get_or_404(id)
    return jsonify({
        'id': t.id, 'name': t.name, 'description': t.description,
        'created_at': t.created_at.isoformat() if t.created_at else None,
        'parameters': [{'id': p.id, 'name': p.name, 'data_type': p.data_type} for p in t.parameters],
        'instances': [{'id': i.id, 'serial_number': i.serial_number, 'status': i.status} for i in t.instances]
    })


@api_bp.route('/systems')
@login_required
def api_systems():
    q = request.args.get('q', '')
    query = SystemInstance.query.join(SystemType)
    if q:
        query = query.filter(db.or_(SystemInstance.serial_number.ilike(f'%{q}%'), SystemType.name.ilike(f'%{q}%')))
    
    systems = query.order_by(SystemInstance.created_at.desc()).all()
    return jsonify([{
        'id': s.id, 'serial_number': s.serial_number, 'status': s.status,
        'system_type': {'id': s.system_type.id, 'name': s.system_type.name},
        'created_at': s.created_at.isoformat() if s.created_at else None,
        'events_count': s.events.count()
    } for s in systems])


@api_bp.route('/systems', methods=['POST'])
@role_required(['admin', 'senior_engineer'])
def api_create_system():
    data = request.get_json()
    if SystemInstance.query.filter_by(serial_number=data['serial_number']).first():
        return jsonify({'error': 'Серийный номер уже существует'}), 400
    
    system = SystemInstance(serial_number=data['serial_number'], system_type_id=data['system_type_id'], status='active')
    db.session.add(system)
    db.session.flush()
    
    st = SystemType.query.get(data['system_type_id'])
    for param in st.parameters:
        value = data.get('parameters', {}).get(str(param.id), '')
        db.session.add(ParameterValue(system_instance_id=system.id, system_parameter_id=param.id, value=value))
    
    db.session.commit()
    return jsonify({'id': system.id, 'success': True})


@api_bp.route('/systems/<int:id>')
@login_required
def api_system(id):
    s = SystemInstance.query.get_or_404(id)
    return jsonify({
        'id': s.id, 'serial_number': s.serial_number, 'status': s.status,
        'created_at': s.created_at.isoformat() if s.created_at else None,
        'system_type': {'id': s.system_type.id, 'name': s.system_type.name},
        'parameters': [{'id': pv.id, 'name': pv.parameter.name, 'value': pv.value, 'data_type': pv.parameter.data_type} for pv in s.parameter_values],
        'events': [{'id': e.id, 'description': e.description, 'timestamp': e.timestamp.isoformat(), 'user': e.created_by.username} for e in s.events.limit(50)],
        'reminders': [{'id': r.id, 'title': r.title, 'due_date': r.due_date.isoformat(), 'is_completed': r.is_completed, 'type': r.reminder_type} for r in s.reminders],
        'attachments': [{'id': a.id, 'filename': a.original_filename, 'size': a.file_size, 'uploaded_at': a.uploaded_at.isoformat()} for a in s.attachments]
    })


@api_bp.route('/systems/<int:id>', methods=['PUT'])
@role_required(['admin', 'senior_engineer'])
def api_update_system(id):
    system = SystemInstance.query.get_or_404(id)
    data = request.get_json()
    
    for pv in system.parameter_values:
        new_value = data.get('parameters', {}).get(str(pv.system_parameter_id), pv.value)
        if pv.value != new_value:
            db.session.add(ParameterChangeLog(parameter_value_id=pv.id, changed_by_user_id=current_user.id, old_value=pv.value, new_value=new_value))
            pv.value = new_value
    
    db.session.commit()
    return jsonify({'success': True})


@api_bp.route('/systems/<int:id>/events', methods=['POST'])
@login_required
def api_add_event(id):
    if not current_user.can_add_events():
        return jsonify({'error': 'Нет прав'}), 403
    
    system = SystemInstance.query.get_or_404(id)
    data = request.get_json()
    
    event = Event(system_instance_id=system.id, created_by_user_id=current_user.id, description=data['description'])
    db.session.add(event)
    db.session.commit()
    
    return jsonify({'id': event.id, 'success': True})


@api_bp.route('/reminders')
@login_required
def api_reminders():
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
    return jsonify([{
        'id': r.id, 'title': r.title, 'type': r.reminder_type,
        'due_date': r.due_date.isoformat(), 'is_completed': r.is_completed,
        'system': {'id': r.system_instance.id, 'serial_number': r.system_instance.serial_number}
    } for r in reminders])


@api_bp.route('/reminders', methods=['POST'])
@role_required(['admin', 'senior_engineer'])
def api_create_reminder():
    data = request.get_json()
    reminder = Reminder(
        system_instance_id=data['system_id'],
        title=data['title'],
        description=data.get('description', ''),
        due_date=datetime.fromisoformat(data['due_date']),
        reminder_type=data.get('type', 'other'),
        created_by_user_id=current_user.id
    )
    db.session.add(reminder)
    db.session.commit()
    return jsonify({'id': reminder.id, 'success': True})


@api_bp.route('/reminders/<int:id>/complete', methods=['POST'])
@login_required
def api_complete_reminder(id):
    reminder = Reminder.query.get_or_404(id)
    reminder.is_completed = True
    reminder.completed_at = datetime.utcnow()
    reminder.completed_by_user_id = current_user.id
    db.session.commit()
    return jsonify({'success': True})


@api_bp.route('/reports/dashboard')
@login_required
def api_dashboard():
    now = datetime.utcnow()
    thirty_days_ago = now - timedelta(days=30)
    
    systems_by_type = db.session.query(SystemType.name, func.count(SystemInstance.id)).outerjoin(SystemInstance).group_by(SystemType.id).all()
    systems_by_status = db.session.query(SystemInstance.status, func.count(SystemInstance.id)).group_by(SystemInstance.status).all()
    events_by_day = db.session.query(func.date(Event.timestamp), func.count(Event.id)).filter(Event.timestamp >= thirty_days_ago).group_by(func.date(Event.timestamp)).order_by(func.date(Event.timestamp)).all()
    events_by_user = db.session.query(User.username, func.count(Event.id)).join(Event, Event.created_by_user_id == User.id).group_by(User.id).all()
    
    return jsonify({
        'systems_by_type': [{'name': n, 'count': c} for n, c in systems_by_type],
        'systems_by_status': [{'status': s, 'count': c} for s, c in systems_by_status],
        'events_by_day': [{'date': str(d), 'count': c} for d, c in events_by_day],
        'events_by_user': [{'user': u, 'count': c} for u, c in events_by_user],
        'recent_events': [{'id': e.id, 'description': e.description[:50], 'timestamp': e.timestamp.isoformat(), 'system': e.system_instance.serial_number, 'user': e.created_by.username} for e in Event.query.order_by(Event.timestamp.desc()).limit(10)]
    })
