"""Маршруты для управления правилами workflow"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import WorkflowRule
import json

workflow_bp = Blueprint('workflow', __name__, url_prefix='/workflow')


def admin_required(f):
    """Декоратор для проверки прав администратора"""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Требуются права администратора', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated_function


@workflow_bp.route('/')
@login_required
@admin_required
def list_rules():
    """Список правил workflow"""
    rules = WorkflowRule.query.order_by(WorkflowRule.priority.desc(), WorkflowRule.name).all()
    return render_template('workflow/list.html', rules=rules)


@workflow_bp.route('/create', methods=['GET', 'POST'])
@login_required
@admin_required
def create_rule():
    """Создать правило"""
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        trigger_type = request.form.get('trigger_type')
        action_type = request.form.get('action_type')
        priority = request.form.get('priority', 0, type=int)
        is_active = request.form.get('is_active') == 'on'
        
        # Условия триггера
        trigger_condition = {}
        if trigger_type == 'status_change':
            trigger_condition['from_status'] = request.form.get('from_status')
            trigger_condition['to_status'] = request.form.get('to_status')
        elif trigger_type == 'parameter_change':
            trigger_condition['parameter_name'] = request.form.get('parameter_name')
            trigger_condition['condition'] = request.form.get('condition')  # >, <, ==, !=
            trigger_condition['value'] = request.form.get('value')
        
        # Параметры действия
        action_params = {}
        if action_type == 'send_notification':
            action_params['message'] = request.form.get('notification_message')
            action_params['recipients'] = request.form.get('recipients', 'all')
        elif action_type == 'create_event':
            action_params['event_type'] = request.form.get('event_type')
            action_params['description'] = request.form.get('event_description')
        elif action_type == 'change_status':
            action_params['new_status'] = request.form.get('new_status')
        
        rule = WorkflowRule(
            name=name,
            description=description,
            trigger_type=trigger_type,
            trigger_condition_json=json.dumps(trigger_condition),
            action_type=action_type,
            action_params_json=json.dumps(action_params),
            priority=priority,
            is_active=is_active,
            created_by_user_id=current_user.id
        )
        
        db.session.add(rule)
        db.session.commit()
        
        flash(f'Правило "{name}" создано', 'success')
        return redirect(url_for('workflow.list_rules'))
    
    return render_template('workflow/create.html')


@workflow_bp.route('/<int:rule_id>')
@login_required
@admin_required
def rule_detail(rule_id):
    """Детали правила"""
    rule = WorkflowRule.query.get_or_404(rule_id)
    trigger_condition = rule.get_trigger_condition()
    action_params = rule.get_action_params()
    
    return render_template('workflow/detail.html',
                         rule=rule,
                         trigger_condition=trigger_condition,
                         action_params=action_params)


@workflow_bp.route('/<int:rule_id>/toggle', methods=['POST'])
@login_required
@admin_required
def toggle_rule(rule_id):
    """Включить/выключить правило"""
    rule = WorkflowRule.query.get_or_404(rule_id)
    rule.is_active = not rule.is_active
    
    db.session.commit()
    
    status = 'включено' if rule.is_active else 'выключено'
    flash(f'Правило "{rule.name}" {status}', 'success')
    return redirect(url_for('workflow.list_rules'))


@workflow_bp.route('/<int:rule_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_rule(rule_id):
    """Удалить правило"""
    rule = WorkflowRule.query.get_or_404(rule_id)
    name = rule.name
    
    db.session.delete(rule)
    db.session.commit()
    
    flash(f'Правило "{name}" удалено', 'success')
    return redirect(url_for('workflow.list_rules'))


def execute_workflow_rules(trigger_type, context):
    """
    Выполнить правила workflow
    
    Args:
        trigger_type: тип триггера (status_change, parameter_change, event_created)
        context: контекст с данными для проверки условий
    """
    from datetime import datetime
    from app.utils.notifications import send_notification
    from app.models import Event
    
    rules = WorkflowRule.query.filter_by(
        trigger_type=trigger_type,
        is_active=True
    ).order_by(WorkflowRule.priority.desc()).all()
    
    for rule in rules:
        try:
            # Проверить условия
            trigger_condition = rule.get_trigger_condition()
            
            if trigger_type == 'status_change':
                if (trigger_condition.get('from_status') == context.get('from_status') and
                    trigger_condition.get('to_status') == context.get('to_status')):
                    # Выполнить действие
                    _execute_action(rule, context)
            
            elif trigger_type == 'parameter_change':
                param_name = trigger_condition.get('parameter_name')
                condition = trigger_condition.get('condition')
                value = trigger_condition.get('value')
                
                if param_name in context.get('parameters', {}):
                    param_value = context['parameters'][param_name]
                    
                    # Проверить условие
                    if _check_condition(param_value, condition, value):
                        _execute_action(rule, context)
            
            # Обновить статистику
            rule.last_executed_at = datetime.utcnow()
            rule.execution_count += 1
            db.session.commit()
            
        except Exception as e:
            print(f"Error executing workflow rule {rule.id}: {e}")
            continue


def _check_condition(value, condition, target):
    """Проверить условие"""
    try:
        value = float(value)
        target = float(target)
        
        if condition == '>':
            return value > target
        elif condition == '<':
            return value < target
        elif condition == '>=':
            return value >= target
        elif condition == '<=':
            return value <= target
        elif condition == '==':
            return value == target
        elif condition == '!=':
            return value != target
    except:
        # Строковое сравнение
        if condition == '==':
            return str(value) == str(target)
        elif condition == '!=':
            return str(value) != str(target)
    
    return False


def _execute_action(rule, context):
    """Выполнить действие правила"""
    from app.utils.notifications import send_notification
    from app.models import Event, SystemInstance
    
    action_params = rule.get_action_params()
    
    if rule.action_type == 'send_notification':
        message = action_params.get('message', '')
        # Заменить переменные в сообщении
        message = message.replace('{system}', context.get('system_serial', ''))
        message = message.replace('{status}', context.get('to_status', ''))
        
        send_notification(
            user_id=context.get('user_id'),
            message=message,
            notification_type='workflow'
        )
    
    elif rule.action_type == 'create_event':
        system_id = context.get('system_id')
        if system_id:
            event = Event(
                system_instance_id=system_id,
                event_type=action_params.get('event_type', 'info'),
                description=action_params.get('description', ''),
                created_by_user_id=context.get('user_id')
            )
            db.session.add(event)
            db.session.commit()
    
    elif rule.action_type == 'change_status':
        system_id = context.get('system_id')
        new_status = action_params.get('new_status')
        
        if system_id and new_status:
            system = SystemInstance.query.get(system_id)
            if system:
                system.status = new_status
                db.session.commit()
