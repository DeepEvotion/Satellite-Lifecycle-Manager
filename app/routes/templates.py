"""Маршруты для работы с шаблонами систем"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import SystemTemplate, SystemType, SystemInstance
import json

templates_bp = Blueprint('templates', __name__, url_prefix='/templates')


@templates_bp.route('/')
@login_required
def list_templates():
    """Список шаблонов"""
    templates = SystemTemplate.query.filter_by(is_public=True).order_by(SystemTemplate.usage_count.desc()).all()
    my_templates = SystemTemplate.query.filter_by(created_by_user_id=current_user.id).all()
    
    return render_template('templates/list.html', templates=templates, my_templates=my_templates)


@templates_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create_template():
    """Создать шаблон"""
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        system_type_id = request.form.get('system_type_id', type=int)
        is_public = request.form.get('is_public') == 'on'
        
        # Получить параметры
        parameters = {}
        for key in request.form:
            if key.startswith('param_'):
                param_name = key[6:]  # Убрать 'param_'
                parameters[param_name] = request.form.get(key)
        
        template = SystemTemplate(
            name=name,
            description=description,
            system_type_id=system_type_id,
            default_parameters_json=json.dumps(parameters),
            is_public=is_public,
            created_by_user_id=current_user.id
        )
        
        db.session.add(template)
        db.session.commit()
        
        flash(f'Шаблон "{name}" создан', 'success')
        return redirect(url_for('templates.list_templates'))
    
    system_types = SystemType.query.order_by(SystemType.name).all()
    return render_template('templates/create.html', system_types=system_types)


@templates_bp.route('/<int:template_id>')
@login_required
def template_detail(template_id):
    """Детали шаблона"""
    template = SystemTemplate.query.get_or_404(template_id)
    return render_template('templates/detail.html', template=template)


@templates_bp.route('/<int:template_id>/use', methods=['POST'])
@login_required
def use_template(template_id):
    """Создать систему из шаблона"""
    template = SystemTemplate.query.get_or_404(template_id)
    
    serial_number = request.form.get('serial_number')
    if not serial_number:
        flash('Укажите серийный номер', 'danger')
        return redirect(url_for('templates.template_detail', template_id=template_id))
    
    # Проверить уникальность
    existing = SystemInstance.query.filter_by(serial_number=serial_number).first()
    if existing:
        flash('Система с таким серийным номером уже существует', 'danger')
        return redirect(url_for('templates.template_detail', template_id=template_id))
    
    # Создать систему
    system = SystemInstance(
        serial_number=serial_number,
        system_type_id=template.system_type_id,
        status='design',
        parameters_json=template.default_parameters_json
    )
    
    db.session.add(system)
    
    # Увеличить счетчик использования
    template.usage_count += 1
    
    db.session.commit()
    
    flash(f'Система "{serial_number}" создана из шаблона', 'success')
    return redirect(url_for('systems.detail', system_id=system.id))


@templates_bp.route('/from-system/<int:system_id>', methods=['GET', 'POST'])
@login_required
def create_from_system(system_id):
    """Создать шаблон из существующей системы"""
    system = SystemInstance.query.get_or_404(system_id)
    
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        is_public = request.form.get('is_public') == 'on'
        
        template = SystemTemplate(
            name=name,
            description=description,
            system_type_id=system.system_type_id,
            default_parameters_json=system.parameters_json,
            is_public=is_public,
            created_by_user_id=current_user.id
        )
        
        db.session.add(template)
        db.session.commit()
        
        flash(f'Шаблон "{name}" создан', 'success')
        return redirect(url_for('templates.list_templates'))
    
    return render_template('templates/create_from_system.html', system=system)
