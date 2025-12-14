from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request, send_file, session
from flask_login import login_required, current_user
from app import db, cache
from app.models import SystemType, SystemInstance, ParameterValue, ParameterChangeLog, User
from app.routes.auth import role_required
import openpyxl
from io import BytesIO

systems_bp = Blueprint('systems', __name__, url_prefix='/systems')


@systems_bp.route('/')
@login_required
def list_systems():
    # Базовый запрос
    query_obj = SystemInstance.query.join(SystemType)
    
    # Поиск
    search = request.args.get('q', '')
    if search:
        query_obj = query_obj.filter(
            db.or_(
                SystemInstance.serial_number.ilike(f'%{search}%'),
                SystemType.name.ilike(f'%{search}%')
            )
        )
    
    # Фильтр по типу системы
    system_type_id = request.args.get('system_type_id', type=int)
    if system_type_id:
        query_obj = query_obj.filter(SystemInstance.system_type_id == system_type_id)
    
    # Фильтр по статусу
    status = request.args.get('status')
    if status:
        query_obj = query_obj.filter(SystemInstance.status == status)
    
    # Фильтр по дате создания
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')
    if date_from:
        from datetime import datetime
        date_from_obj = datetime.strptime(date_from, '%Y-%m-%d')
        query_obj = query_obj.filter(SystemInstance.created_at >= date_from_obj)
    if date_to:
        from datetime import datetime
        date_to_obj = datetime.strptime(date_to, '%Y-%m-%d')
        query_obj = query_obj.filter(SystemInstance.created_at <= date_to_obj)
    
    # Фильтр "с событиями"
    with_events = request.args.get('with_events')
    if with_events == 'true':
        query_obj = query_obj.filter(SystemInstance.events.any())
    
    # Сортировка
    sort = request.args.get('sort', 'created_at')
    order = request.args.get('order', 'desc')
    
    # Определяем поле для сортировки
    sort_column = SystemInstance.created_at  # по умолчанию
    if sort == 'id':
        sort_column = SystemInstance.id
    elif sort == 'serial_number':
        sort_column = SystemInstance.serial_number
    elif sort == 'status':
        sort_column = SystemInstance.status
    elif sort == 'system_type.name':
        sort_column = SystemType.name
    elif sort == 'created_at':
        sort_column = SystemInstance.created_at
    
    # Применяем сортировку
    if order == 'desc':
        query_obj = query_obj.order_by(sort_column.desc())
    else:
        query_obj = query_obj.order_by(sort_column.asc())
    
    # Пагинация
    page = request.args.get('page', 1, type=int)
    per_page = 20
    pagination = query_obj.paginate(
        page=page, per_page=per_page, error_out=False
    )
    systems = pagination.items
    
    # Получаем все типы систем для фильтра
    system_types = SystemType.query.all()
    
    # Сохраняем фильтры в сессии
    session['systems_filters'] = {
        'q': search,
        'system_type_id': system_type_id,
        'status': status,
        'date_from': date_from,
        'date_to': date_to,
        'with_events': with_events,
        'sort': sort,
        'order': order
    }
    
    return render_template('systems/list.html', 
                         systems=systems, 
                         pagination=pagination,
                         system_types=system_types,
                         query=search)


@systems_bp.route('/new', methods=['GET', 'POST'])
@role_required(['admin', 'senior_engineer'])
def new_system():
    system_types = SystemType.query.order_by(SystemType.name).all()
    
    if request.method == 'POST':
        serial_number = request.form.get('serial_number')
        system_type_id = request.form.get('system_type_id')
        
        if SystemInstance.query.filter_by(serial_number=serial_number).first():
            flash('Система с таким серийным номером уже существует', 'error')
            return render_template('systems/new.html', system_types=system_types)
        
        system = SystemInstance(serial_number=serial_number, system_type_id=system_type_id, status='active')
        db.session.add(system)
        db.session.flush()
        
        system_type = SystemType.query.get(system_type_id)
        for param in system_type.parameters:
            value = request.form.get(f'param_{param.id}', '')
            pv = ParameterValue(system_instance_id=system.id, system_parameter_id=param.id, value=value)
            db.session.add(pv)
        
        db.session.commit()
        flash('Система успешно создана', 'success')
        return redirect(url_for('systems.view_system', id=system.id))
    
    return render_template('systems/new.html', system_types=system_types)


@systems_bp.route('/<int:id>')
@login_required
def view_system(id):
    system = SystemInstance.query.get_or_404(id)
    return render_template('systems/view.html', system=system, now=datetime.utcnow())


@systems_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@role_required(['admin', 'senior_engineer'])
def edit_system(id):
    system = SystemInstance.query.get_or_404(id)
    
    if request.method == 'POST':
        for pv in system.parameter_values:
            new_value = request.form.get(f'param_{pv.system_parameter_id}', '')
            old_value = pv.value
            
            if old_value != new_value:
                log = ParameterChangeLog(
                    parameter_value_id=pv.id,
                    changed_by_user_id=current_user.id,
                    old_value=old_value,
                    new_value=new_value
                )
                db.session.add(log)
                pv.value = new_value
        
        db.session.commit()
        flash('Параметры успешно обновлены', 'success')
        return redirect(url_for('systems.view_system', id=system.id))
    
    return render_template('systems/edit.html', system=system)


@systems_bp.route('/api/parameters/<int:type_id>')
@login_required
def get_parameters(type_id):
    system_type = SystemType.query.get_or_404(type_id)
    params = [{'id': p.id, 'name': p.name, 'data_type': p.data_type} for p in system_type.parameters]
    return {'parameters': params}


@systems_bp.route('/<int:id>/parameter-history')
@login_required
def parameter_history(id):
    """История изменений параметров системы"""
    system = SystemInstance.query.get_or_404(id)
    
    # Базовый запрос
    query = db.session.query(ParameterChangeLog).join(
        ParameterValue
    ).filter(
        ParameterValue.system_instance_id == id
    )
    
    # Фильтры
    parameter_id = request.args.get('parameter_id', type=int)
    if parameter_id:
        query = query.filter(ParameterValue.system_parameter_id == parameter_id)
    
    user_id = request.args.get('user_id', type=int)
    if user_id:
        query = query.filter(ParameterChangeLog.changed_by_user_id == user_id)
    
    date_from = request.args.get('date_from')
    if date_from:
        query = query.filter(ParameterChangeLog.changed_at >= date_from)
    
    date_to = request.args.get('date_to')
    if date_to:
        query = query.filter(ParameterChangeLog.changed_at <= date_to)
    
    # Пагинация
    page = request.args.get('page', 1, type=int)
    per_page = 50
    pagination = query.order_by(ParameterChangeLog.changed_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    # Получить всех пользователей для фильтра
    users = User.query.all()
    
    return render_template('systems/parameter_history.html',
                          system=system,
                          logs=pagination.items,
                          pagination=pagination,
                          users=users)


@systems_bp.route('/<int:id>/export-parameter-history')
@login_required
def export_parameter_history(id):
    """Экспорт истории изменений в Excel"""
    system = SystemInstance.query.get_or_404(id)
    
    logs = db.session.query(ParameterChangeLog).join(
        ParameterValue
    ).filter(
        ParameterValue.system_instance_id == id
    ).order_by(ParameterChangeLog.changed_at.desc()).all()
    
    # Создать Excel файл
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "История изменений"
    
    # Заголовки
    ws.append(['Дата и время', 'Параметр', 'Старое значение', 'Новое значение', 'Изменил'])
    
    # Данные
    for log in logs:
        ws.append([
            log.changed_at.strftime('%d.%m.%Y %H:%M:%S'),
            log.parameter_value.parameter.name,
            log.old_value or 'N/A',
            log.new_value or 'N/A',
            log.changed_by.username
        ])
    
    # Сохранить в память
    output = BytesIO()
    wb.save(output)
    output.seek(0)
    
    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f'parameter_history_{system.serial_number}_{datetime.now().strftime("%Y%m%d")}.xlsx'
    )



@systems_bp.route('/<int:id>/delete', methods=['POST'])
@role_required(['admin'])
def delete_system(id):
    """Мягкое удаление системы (только админ)"""
    system = SystemInstance.query.get_or_404(id)
    
    # Просто удаляем систему из базы
    db.session.delete(system)
    db.session.commit()
    
    flash(f'Система {system.serial_number} перемещена в архив', 'success')
    return redirect(url_for('systems.list_systems'))


# Функции восстановления и списка удаленных убраны, так как убрали мягкое удаление
    
    return render_template('systems/deleted.html', systems=deleted_systems)



@systems_bp.route('/<int:id>/change-status', methods=['POST'])
@role_required(['admin', 'senior_engineer'])
def change_status(id):
    """Изменить статус системы с валидацией и автоматическими действиями"""
    from app.models import SystemStatus, StatusChangeLog, User
    from app.utils.notifications import create_notification
    from app.utils.email import send_system_status_changed_email
    
    system = SystemInstance.query.get_or_404(id)
    new_status = request.form.get('new_status')
    comment = request.form.get('comment', '')
    
    if not new_status:
        flash('Не указан новый статус', 'error')
        return redirect(url_for('systems.view_system', id=id))
    
    try:
        old_status = system.status
        system.change_status(new_status, current_user.id, comment)
        db.session.commit()
        
        # Очистить кэш
        cache.delete_memoized('get_system_stats')
        
        status_name = dict(SystemStatus.CHOICES).get(new_status, new_status)
        flash(f'Статус изменен на "{status_name}"', 'success')
        
        # АВТОМАТИЧЕСКИЕ ДЕЙСТВИЯ ПРИ СМЕНЕ СТАТУСА
        
        # 1. Уведомить всех администраторов
        admins = User.query.filter_by(role='admin').all()
        for admin in admins:
            if admin.id != current_user.id:
                create_notification(
                    user_id=admin.id,
                    title=f'Изменен статус системы {system.serial_number}',
                    message=f'{current_user.username} изменил статус с "{old_status}" на "{new_status}"',
                    notification_type='info',
                    link=f'/systems/{system.id}'
                )
                # Отправить email если есть
                if admin.email:
                    send_system_status_changed_email(admin, system, old_status, new_status)
        
        # 2. Автоматические проверки при переходе в operational
        if new_status == SystemStatus.OPERATIONAL:
            # Проверить что все параметры заполнены
            empty_params = [pv for pv in system.parameter_values if not pv.value]
            if empty_params:
                flash(f'Внимание: {len(empty_params)} параметров не заполнены', 'warning')
            
            # Создать напоминание о первой проверке через месяц
            from app.models import Reminder
            from datetime import timedelta
            reminder = Reminder(
                system_instance_id=system.id,
                title='Первая проверка после ввода в эксплуатацию',
                description='Провести проверку системы через месяц после ввода в эксплуатацию',
                due_date=datetime.utcnow() + timedelta(days=30),
                reminder_type='check',
                created_by_user_id=current_user.id
            )
            db.session.add(reminder)
            db.session.commit()
        
        # 3. Автоматическое создание события
        from app.models import Event
        event = Event(
            system_instance_id=system.id,
            created_by_user_id=current_user.id,
            description=f'Статус изменен: {old_status} → {new_status}. {comment if comment else ""}'
        )
        db.session.add(event)
        db.session.commit()
        
    except ValueError as e:
        flash(str(e), 'error')
    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка при изменении статуса: {str(e)}', 'error')
    
    return redirect(url_for('systems.view_system', id=id))


@systems_bp.route('/<int:id>/status-history')
@login_required
def status_history(id):
    """История изменения статусов системы"""
    from app.models import StatusChangeLog
    
    system = SystemInstance.query.get_or_404(id)
    history = StatusChangeLog.query.filter_by(
        system_instance_id=id
    ).order_by(StatusChangeLog.changed_at.desc()).all()
    
    return render_template('systems/status_history.html', system=system, history=history)
