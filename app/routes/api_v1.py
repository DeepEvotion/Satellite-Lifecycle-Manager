"""
REST API v1 с Swagger документацией
"""
from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from app import db
from app.models import SystemInstance, SystemType, Event, ParameterValue, SystemParameter
from datetime import datetime

api_v1_bp = Blueprint('api_v1', __name__, url_prefix='/api/v1')


@api_v1_bp.route('/systems', methods=['GET'])
@login_required
def get_systems():
    """
    Получить список всех систем
    ---
    tags:
      - Systems
    parameters:
      - name: page
        in: query
        type: integer
        default: 1
      - name: per_page
        in: query
        type: integer
        default: 20
      - name: status
        in: query
        type: string
    responses:
      200:
        description: Список систем
        schema:
          type: object
          properties:
            systems:
              type: array
            total:
              type: integer
            page:
              type: integer
            per_page:
              type: integer
    """
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status')
    
    query = SystemInstance.query
    
    if status:
        query = query.filter_by(status=status)
    
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    systems = []
    for system in pagination.items:
        systems.append({
            'id': system.id,
            'serial_number': system.serial_number,
            'status': system.status,
            'system_type': {
                'id': system.system_type.id,
                'name': system.system_type.name
            },
            'created_at': system.created_at.isoformat(),
            'events_count': system.events.count()
        })
    
    return jsonify({
        'systems': systems,
        'total': pagination.total,
        'page': pagination.page,
        'per_page': pagination.per_page,
        'pages': pagination.pages
    })


@api_v1_bp.route('/systems/<int:system_id>', methods=['GET'])
@login_required
def get_system(system_id):
    """
    Получить информацию о системе
    ---
    tags:
      - Systems
    parameters:
      - name: system_id
        in: path
        type: integer
        required: true
    responses:
      200:
        description: Информация о системе
      404:
        description: Система не найдена
    """
    system = SystemInstance.query.get_or_404(system_id)
    
    parameters = []
    for pv in system.parameter_values:
        parameters.append({
            'name': pv.parameter.name,
            'value': pv.value,
            'data_type': pv.parameter.data_type
        })
    
    events = []
    for event in system.events.order_by(Event.timestamp.desc()).limit(10):
        events.append({
            'id': event.id,
            'description': event.description,
            'timestamp': event.timestamp.isoformat(),
            'created_by': event.created_by.username
        })
    
    return jsonify({
        'id': system.id,
        'serial_number': system.serial_number,
        'status': system.status,
        'system_type': {
            'id': system.system_type.id,
            'name': system.system_type.name,
            'description': system.system_type.description
        },
        'parameters': parameters,
        'events': events,
        'created_at': system.created_at.isoformat()
    })


@api_v1_bp.route('/systems', methods=['POST'])
@login_required
def create_system():
    """
    Создать новую систему
    ---
    tags:
      - Systems
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - serial_number
            - system_type_id
          properties:
            serial_number:
              type: string
            system_type_id:
              type: integer
            status:
              type: string
            parameters:
              type: object
    responses:
      201:
        description: Система создана
      400:
        description: Ошибка валидации
      403:
        description: Нет прав
    """
    if not current_user.can_manage_systems():
        return jsonify({'error': 'Нет прав для создания систем'}), 403
    
    data = request.get_json()
    
    if not data or 'serial_number' not in data or 'system_type_id' not in data:
        return jsonify({'error': 'Не указаны обязательные поля'}), 400
    
    # Проверка уникальности
    if SystemInstance.query.filter_by(serial_number=data['serial_number']).first():
        return jsonify({'error': 'Система с таким серийным номером уже существует'}), 400
    
    try:
        system = SystemInstance(
            serial_number=data['serial_number'],
            system_type_id=data['system_type_id'],
            status=data.get('status', 'design')
        )
        db.session.add(system)
        db.session.flush()
        
        # Добавить параметры
        system_type = SystemType.query.get(data['system_type_id'])
        parameters = data.get('parameters', {})
        
        for param in system_type.parameters:
            value = parameters.get(param.name, '')
            pv = ParameterValue(
                system_instance_id=system.id,
                system_parameter_id=param.id,
                value=value
            )
            db.session.add(pv)
        
        db.session.commit()
        
        return jsonify({
            'id': system.id,
            'serial_number': system.serial_number,
            'message': 'Система успешно создана'
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@api_v1_bp.route('/systems/<int:system_id>/events', methods=['POST'])
@login_required
def add_event(system_id):
    """
    Добавить событие к системе
    ---
    tags:
      - Events
    parameters:
      - name: system_id
        in: path
        type: integer
        required: true
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - description
          properties:
            description:
              type: string
    responses:
      201:
        description: Событие создано
      400:
        description: Ошибка валидации
      404:
        description: Система не найдена
    """
    system = SystemInstance.query.get_or_404(system_id)
    
    if not current_user.can_add_events():
        return jsonify({'error': 'Нет прав для добавления событий'}), 403
    
    data = request.get_json()
    
    if not data or 'description' not in data:
        return jsonify({'error': 'Не указано описание события'}), 400
    
    try:
        event = Event(
            system_instance_id=system_id,
            created_by_user_id=current_user.id,
            description=data['description']
        )
        db.session.add(event)
        db.session.commit()
        
        return jsonify({
            'id': event.id,
            'description': event.description,
            'timestamp': event.timestamp.isoformat(),
            'message': 'Событие успешно добавлено'
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@api_v1_bp.route('/system-types', methods=['GET'])
@login_required
def get_system_types():
    """
    Получить список типов систем
    ---
    tags:
      - System Types
    responses:
      200:
        description: Список типов систем
    """
    types = SystemType.query.all()
    
    result = []
    for st in types:
        result.append({
            'id': st.id,
            'name': st.name,
            'description': st.description,
            'parameters_count': len(st.parameters),
            'systems_count': st.instances.count()
        })
    
    return jsonify({'system_types': result})


@api_v1_bp.route('/system-types/<int:type_id>/parameters', methods=['GET'])
@login_required
def get_type_parameters(type_id):
    """
    Получить параметры типа системы
    ---
    tags:
      - System Types
    parameters:
      - name: type_id
        in: path
        type: integer
        required: true
    responses:
      200:
        description: Список параметров
      404:
        description: Тип не найден
    """
    system_type = SystemType.query.get_or_404(type_id)
    
    parameters = []
    for param in system_type.parameters:
        parameters.append({
            'id': param.id,
            'name': param.name,
            'data_type': param.data_type
        })
    
    return jsonify({
        'system_type': {
            'id': system_type.id,
            'name': system_type.name
        },
        'parameters': parameters
    })


@api_v1_bp.route('/stats', methods=['GET'])
@login_required
def get_stats():
    """
    Получить общую статистику
    ---
    tags:
      - Statistics
    responses:
      200:
        description: Статистика системы
    """
    from sqlalchemy import func
    
    total_systems = SystemInstance.query.count()
    total_types = SystemType.query.count()
    total_events = Event.query.count()
    
    # Статистика по статусам
    status_stats = db.session.query(
        SystemInstance.status,
        func.count(SystemInstance.id)
    ).group_by(SystemInstance.status).all()
    
    status_distribution = {status: count for status, count in status_stats}
    
    return jsonify({
        'total_systems': total_systems,
        'total_types': total_types,
        'total_events': total_events,
        'status_distribution': status_distribution
    })


# Swagger UI
@api_v1_bp.route('/docs')
def api_docs():
    """Swagger UI документация"""
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>API Documentation</title>
        <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@4/swagger-ui.css">
    </head>
    <body>
        <div id="swagger-ui"></div>
        <script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@4/swagger-ui-bundle.js"></script>
        <script>
            SwaggerUIBundle({
                url: '/api/v1/swagger.json',
                dom_id: '#swagger-ui',
            });
        </script>
    </body>
    </html>
    '''


@api_v1_bp.route('/swagger.json')
def swagger_spec():
    """Swagger спецификация"""
    spec = {
        'swagger': '2.0',
        'info': {
            'title': 'Satellite Lifecycle API',
            'description': 'REST API для управления жизненным циклом бортовых систем спутников',
            'version': '1.0.0'
        },
        'basePath': '/api/v1',
        'schemes': ['http', 'https'],
        'consumes': ['application/json'],
        'produces': ['application/json'],
        'tags': [
            {'name': 'Systems', 'description': 'Операции с системами'},
            {'name': 'Events', 'description': 'Операции с событиями'},
            {'name': 'System Types', 'description': 'Типы систем'},
            {'name': 'Statistics', 'description': 'Статистика'}
        ],
        'paths': {
            '/systems': {
                'get': {
                    'tags': ['Systems'],
                    'summary': 'Получить список систем',
                    'parameters': [
                        {'name': 'page', 'in': 'query', 'type': 'integer'},
                        {'name': 'per_page', 'in': 'query', 'type': 'integer'},
                        {'name': 'status', 'in': 'query', 'type': 'string'}
                    ],
                    'responses': {'200': {'description': 'Успешно'}}
                },
                'post': {
                    'tags': ['Systems'],
                    'summary': 'Создать систему',
                    'parameters': [{
                        'name': 'body',
                        'in': 'body',
                        'required': True,
                        'schema': {
                            'type': 'object',
                            'properties': {
                                'serial_number': {'type': 'string'},
                                'system_type_id': {'type': 'integer'}
                            }
                        }
                    }],
                    'responses': {'201': {'description': 'Создано'}}
                }
            }
        }
    }
    return jsonify(spec)
