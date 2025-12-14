from flask_socketio import emit, join_room, leave_room
from flask_login import current_user
from flask import request
from app import socketio, db
from app.models import SystemInstance, Event, User
from datetime import datetime

# Хранилище активных пользователей
active_users = {}
user_rooms = {}


@socketio.on('connect')
def handle_connect():
    """Подключение пользователя"""
    if current_user.is_authenticated:
        active_users[current_user.id] = request.sid
        user_rooms[current_user.id] = []
        
        emit('user_connected', {
            'user_id': current_user.id,
            'username': current_user.username,
            'timestamp': datetime.utcnow().isoformat()
        }, broadcast=True)
        
        online_users = [{'id': uid, 'username': User.query.get(uid).username if User.query.get(uid) else 'Unknown'} 
                       for uid in active_users.keys()]
        emit('online_users_update', {'users': online_users})


@socketio.on('disconnect')
def handle_disconnect():
    """Отключение пользователя"""
    if current_user.is_authenticated and current_user.id in active_users:
        if current_user.id in user_rooms:
            for room in user_rooms[current_user.id]:
                leave_room(room)
            del user_rooms[current_user.id]
        
        del active_users[current_user.id]
        emit('user_disconnected', {'user_id': current_user.id, 'timestamp': datetime.utcnow().isoformat()}, broadcast=True)


@socketio.on('join_system')
def handle_join_system(data):
    """Подписаться на обновления системы"""
    if not current_user.is_authenticated:
        return
    
    system_id = data.get('system_id')
    if not system_id:
        return
    
    room = f'system_{system_id}'
    join_room(room)
    
    if current_user.id not in user_rooms:
        user_rooms[current_user.id] = []
    user_rooms[current_user.id].append(room)
    
    emit('joined_system', {
        'system_id': system_id,
        'message': f'{current_user.username} просматривает систему',
        'timestamp': datetime.utcnow().isoformat()
    }, room=room)


@socketio.on('leave_system')
def handle_leave_system(data):
    """Отписаться от обновлений системы"""
    if not current_user.is_authenticated:
        return
    
    system_id = data.get('system_id')
    if not system_id:
        return
    
    room = f'system_{system_id}'
    leave_room(room)
    
    if current_user.id in user_rooms and room in user_rooms[current_user.id]:
        user_rooms[current_user.id].remove(room)


@socketio.on('new_event')
def handle_new_event(data):
    """Создать событие в реальном времени"""
    if not current_user.is_authenticated:
        emit('error', {'message': 'Не авторизован'})
        return
    
    system_id = data.get('system_id')
    description = data.get('description', '').strip()
    
    if not system_id or not description:
        emit('error', {'message': 'Не указаны обязательные поля'})
        return
    
    try:
        event = Event(
            system_instance_id=system_id,
            created_by_user_id=current_user.id,
            description=description
        )
        db.session.add(event)
        db.session.commit()
        
        room = f'system_{system_id}'
        emit('event_created', {
            'event': {
                'id': event.id,
                'description': event.description,
                'timestamp': event.timestamp.isoformat(),
                'created_by': current_user.username
            },
            'system_id': system_id
        }, room=room)
        
    except Exception as e:
        db.session.rollback()
        emit('error', {'message': str(e)})


@socketio.on('typing_start')
def handle_typing_start(data):
    """Пользователь начал печатать"""
    if not current_user.is_authenticated:
        return
    
    system_id = data.get('system_id')
    if not system_id:
        return
    
    room = f'system_{system_id}'
    emit('user_typing', {
        'user_id': current_user.id,
        'username': current_user.username,
        'system_id': system_id,
        'typing': True
    }, room=room, include_self=False)


@socketio.on('typing_stop')
def handle_typing_stop(data):
    """Пользователь перестал печатать"""
    if not current_user.is_authenticated:
        return
    
    system_id = data.get('system_id')
    if not system_id:
        return
    
    room = f'system_{system_id}'
    emit('user_typing', {
        'user_id': current_user.id,
        'username': current_user.username,
        'system_id': system_id,
        'typing': False
    }, room=room, include_self=False)


@socketio.on('new_comment')
def handle_new_comment(data):
    """Создать комментарий в реальном времени"""
    if not current_user.is_authenticated:
        emit('error', {'message': 'Не авторизован'})
        return
    
    system_id = data.get('system_id')
    comment_text = data.get('comment', '').strip()
    
    if not system_id or not comment_text:
        emit('error', {'message': 'Не указаны обязательные поля'})
        return
    
    try:
        from app.models import Comment
        comment = Comment(
            system_instance_id=system_id,
            user_id=current_user.id,
            content=comment_text
        )
        db.session.add(comment)
        db.session.commit()
        
        room = f'system_{system_id}'
        emit('comment_created', {
            'comment': {
                'id': comment.id,
                'content': comment.content,
                'created_at': comment.created_at.isoformat(),
                'user': {
                    'id': current_user.id,
                    'username': current_user.username
                }
            },
            'system_id': system_id
        }, room=room)
        
    except Exception as e:
        db.session.rollback()
        emit('error', {'message': str(e)})


@socketio.on('parameter_update')
def handle_parameter_update(data):
    """Обновление параметра в реальном времени"""
    if not current_user.is_authenticated:
        emit('error', {'message': 'Не авторизован'})
        return
    
    system_id = data.get('system_id')
    parameter_id = data.get('parameter_id')
    new_value = data.get('value')
    
    if not all([system_id, parameter_id, new_value is not None]):
        emit('error', {'message': 'Не указаны обязательные поля'})
        return
    
    try:
        from app.models import ParameterValue, ParameterChangeLog
        
        # Находим или создаем значение параметра
        param_value = ParameterValue.query.filter_by(
            system_instance_id=system_id,
            system_parameter_id=parameter_id
        ).first()
        
        old_value = param_value.value if param_value else None
        
        if not param_value:
            param_value = ParameterValue(
                system_instance_id=system_id,
                system_parameter_id=parameter_id,
                value=str(new_value)
            )
            db.session.add(param_value)
        else:
            param_value.value = str(new_value)
        
        # Создаем лог изменения
        change_log = ParameterChangeLog(
            parameter_value_id=param_value.id,
            old_value=old_value,
            new_value=str(new_value),
            changed_by_user_id=current_user.id
        )
        db.session.add(change_log)
        db.session.commit()
        
        room = f'system_{system_id}'
        emit('parameter_updated', {
            'parameter_id': parameter_id,
            'old_value': old_value,
            'new_value': str(new_value),
            'system_id': system_id,
            'changed_by': current_user.username,
            'timestamp': change_log.changed_at.isoformat()
        }, room=room)
        
    except Exception as e:
        db.session.rollback()
        emit('error', {'message': str(e)})


@socketio.on('status_change')
def handle_status_change(data):
    """Изменение статуса системы в реальном времени"""
    if not current_user.is_authenticated:
        emit('error', {'message': 'Не авторизован'})
        return
    
    system_id = data.get('system_id')
    new_status = data.get('status')
    comment = data.get('comment', '')
    
    if not system_id or not new_status:
        emit('error', {'message': 'Не указаны обязательные поля'})
        return
    
    try:
        system = SystemInstance.query.get(system_id)
        if not system:
            emit('error', {'message': 'Система не найдена'})
            return
        
        old_status = system.status
        system.status = new_status
        
        # Создаем событие об изменении статуса
        event = Event(
            system_instance_id=system_id,
            description=f"Статус изменен: {old_status} → {new_status}" + (f". {comment}" if comment else ""),
            created_by_user_id=current_user.id
        )
        db.session.add(event)
        db.session.commit()
        
        room = f'system_{system_id}'
        emit('status_changed', {
            'system_id': system_id,
            'old_status': old_status,
            'new_status': new_status,
            'comment': comment,
            'changed_by': current_user.username,
            'timestamp': event.timestamp.isoformat()
        }, room=room)
        
        # Уведомляем всех пользователей о критических изменениях
        if new_status in ['inactive', 'decommissioned']:
            emit('critical_status_change', {
                'system_id': system_id,
                'system_name': system.serial_number,
                'new_status': new_status,
                'changed_by': current_user.username
            }, broadcast=True)
        
    except Exception as e:
        db.session.rollback()
        emit('error', {'message': str(e)})


@socketio.on('request_sync')
def handle_request_sync(data):
    """Запрос синхронизации данных"""
    if not current_user.is_authenticated:
        return
    
    system_id = data.get('system_id')
    if not system_id:
        return
    
    try:
        system = SystemInstance.query.get(system_id)
        if not system:
            emit('error', {'message': 'Система не найдена'})
            return
        
        # Отправляем актуальные данные системы
        recent_events = Event.query.filter_by(
            system_instance_id=system_id
        ).order_by(Event.timestamp.desc()).limit(10).all()
        
        recent_comments = Comment.query.filter_by(
            system_instance_id=system_id
        ).order_by(Comment.created_at.desc()).limit(10).all()
        
        emit('sync_data', {
            'system': {
                'id': system.id,
                'serial_number': system.serial_number,
                'status': system.status,
                'system_type': system.system_type.name
            },
            'events': [{
                'id': event.id,
                'description': event.description,
                'timestamp': event.timestamp.isoformat(),
                'created_by': User.query.get(event.created_by_user_id).username if event.created_by_user_id else 'Система'
            } for event in recent_events],
            'comments': [{
                'id': comment.id,
                'content': comment.content,
                'created_at': comment.created_at.isoformat(),
                'user': comment.user.username
            } for comment in recent_comments]
        })
        
    except Exception as e:
        emit('error', {'message': str(e)})
