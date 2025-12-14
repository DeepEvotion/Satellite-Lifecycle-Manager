"""
Kanban доска для визуализации статусов систем
"""
from flask import Blueprint, render_template, jsonify, request
from flask_login import login_required
from app import db
from app.models import SystemInstance, SystemType, SystemStatus
from app.routes.auth import role_required

kanban_bp = Blueprint('kanban', __name__, url_prefix='/kanban')


@kanban_bp.route('/')
@login_required
def board():
    """Kanban доска"""
    # Получить все системы, сгруппированные по статусам
    systems_by_status = {}
    
    for status_code, status_name in SystemStatus.CHOICES:
        systems = SystemInstance.query.filter_by(
            status=status_code
        ).all()
        systems_by_status[status_code] = {
            'name': status_name,
            'systems': systems,
            'count': len(systems)
        }
    
    # Типы систем для фильтрации
    system_types = SystemType.query.all()
    
    return render_template('kanban/board.html',
                          systems_by_status=systems_by_status,
                          system_types=system_types,
                          status_choices=SystemStatus.CHOICES)


@kanban_bp.route('/move', methods=['POST'])
@role_required(['admin', 'senior_engineer'])
def move_system():
    """Переместить систему между статусами (drag & drop)"""
    data = request.get_json()
    system_id = data.get('system_id')
    new_status = data.get('new_status')
    
    if not system_id or not new_status:
        return jsonify({'success': False, 'message': 'Не указаны параметры'}), 400
    
    system = SystemInstance.query.get_or_404(system_id)
    
    try:
        from flask_login import current_user
        system.change_status(new_status, current_user.id, 'Изменено через Kanban доску')
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Статус изменен на {dict(SystemStatus.CHOICES).get(new_status)}'
        })
    except ValueError as e:
        return jsonify({'success': False, 'message': str(e)}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'Ошибка: {str(e)}'}), 500
