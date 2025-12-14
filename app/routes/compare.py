"""Маршруты для сравнения систем"""
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from app.models import SystemInstance

compare_bp = Blueprint('compare', __name__, url_prefix='/compare')


@compare_bp.route('/systems')
@login_required
def compare_systems():
    """Сравнить несколько систем"""
    system_ids = request.args.getlist('ids')
    
    if len(system_ids) < 2:
        flash('Выберите минимум 2 системы для сравнения', 'warning')
        return redirect(url_for('systems.list_systems'))
    
    if len(system_ids) > 5:
        flash('Можно сравнить максимум 5 систем', 'warning')
        system_ids = system_ids[:5]
    
    systems = []
    for system_id in system_ids:
        system = SystemInstance.query.get(system_id)
        if system:
            systems.append(system)
    
    if len(systems) < 2:
        flash('Недостаточно систем для сравнения', 'danger')
        return redirect(url_for('systems.list_systems'))
    
    # Собрать все уникальные параметры
    all_params = set()
    for system in systems:
        params = system.get_parameters()
        all_params.update(params.keys())
    
    # Создать таблицу сравнения
    comparison = {}
    for param in sorted(all_params):
        comparison[param] = {}
        for system in systems:
            params = system.get_parameters()
            comparison[param][system.id] = params.get(param, '-')
    
    return render_template('compare/systems.html',
                         systems=systems,
                         comparison=comparison)


@compare_bp.route('/select')
@login_required
def select_systems():
    """Выбор систем для сравнения"""
    # Получить все системы для выбора
    systems = SystemInstance.query.order_by(SystemInstance.serial_number).all()
    
    return render_template('compare/select.html', systems=systems)
