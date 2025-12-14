"""Маршруты для версионирования систем (снимки)"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import SystemSnapshot, SystemInstance
import json
from datetime import datetime

snapshots_bp = Blueprint('snapshots', __name__, url_prefix='/snapshots')


@snapshots_bp.route('/system/<int:system_id>')
@login_required
def system_snapshots(system_id):
    """Список снимков системы"""
    system = SystemInstance.query.get_or_404(system_id)
    snapshots = SystemSnapshot.query.filter_by(system_instance_id=system_id)\
        .order_by(SystemSnapshot.created_at.desc()).all()
    
    return render_template('snapshots/list.html', system=system, snapshots=snapshots)


@snapshots_bp.route('/create/<int:system_id>', methods=['POST'])
@login_required
def create_snapshot(system_id):
    """Создать снимок системы"""
    system = SystemInstance.query.get_or_404(system_id)
    
    if not current_user.can_manage_systems():
        flash('Недостаточно прав', 'danger')
        return redirect(url_for('systems.detail', system_id=system_id))
    
    comment = request.form.get('comment', '')
    
    # Получить номер версии
    last_snapshot = SystemSnapshot.query.filter_by(system_instance_id=system_id)\
        .order_by(SystemSnapshot.version.desc()).first()
    
    version = (last_snapshot.version + 1) if last_snapshot else 1
    
    # Создать снимок
    snapshot = SystemSnapshot(
        system_instance_id=system_id,
        version=version,
        status=system.status,
        parameters_json=system.parameters_json,
        created_by_user_id=current_user.id,
        comment=comment
    )
    
    db.session.add(snapshot)
    db.session.commit()
    
    flash(f'Снимок версии {version} создан', 'success')
    return redirect(url_for('snapshots.system_snapshots', system_id=system_id))


@snapshots_bp.route('/<int:snapshot_id>')
@login_required
def snapshot_detail(snapshot_id):
    """Детали снимка"""
    snapshot = SystemSnapshot.query.get_or_404(snapshot_id)
    parameters = snapshot.get_parameters()
    
    return render_template('snapshots/detail.html', snapshot=snapshot, parameters=parameters)


@snapshots_bp.route('/restore/<int:snapshot_id>', methods=['POST'])
@login_required
def restore_snapshot(snapshot_id):
    """Восстановить систему из снимка"""
    snapshot = SystemSnapshot.query.get_or_404(snapshot_id)
    system = snapshot.system_instance
    
    if not current_user.can_manage_systems():
        flash('Недостаточно прав', 'danger')
        return redirect(url_for('systems.detail', system_id=system.id))
    
    # Создать снимок текущего состояния перед восстановлением
    last_snapshot = SystemSnapshot.query.filter_by(system_instance_id=system.id)\
        .order_by(SystemSnapshot.version.desc()).first()
    
    backup_version = (last_snapshot.version + 1) if last_snapshot else 1
    
    backup = SystemSnapshot(
        system_instance_id=system.id,
        version=backup_version,
        status=system.status,
        parameters_json=system.parameters_json,
        created_by_user_id=current_user.id,
        comment=f'Автоматический снимок перед восстановлением версии {snapshot.version}'
    )
    db.session.add(backup)
    
    # Восстановить из снимка
    system.status = snapshot.status
    system.parameters_json = snapshot.parameters_json
    
    db.session.commit()
    
    flash(f'Система восстановлена из версии {snapshot.version}', 'success')
    return redirect(url_for('systems.detail', system_id=system.id))


@snapshots_bp.route('/compare/<int:snapshot1_id>/<int:snapshot2_id>')
@login_required
def compare_snapshots(snapshot1_id, snapshot2_id):
    """Сравнить два снимка"""
    snapshot1 = SystemSnapshot.query.get_or_404(snapshot1_id)
    snapshot2 = SystemSnapshot.query.get_or_404(snapshot2_id)
    
    if snapshot1.system_instance_id != snapshot2.system_instance_id:
        flash('Снимки принадлежат разным системам', 'danger')
        return redirect(url_for('systems.list_systems'))
    
    params1 = snapshot1.get_parameters()
    params2 = snapshot2.get_parameters()
    
    # Найти различия
    all_keys = set(params1.keys()) | set(params2.keys())
    differences = {}
    
    for key in all_keys:
        val1 = params1.get(key)
        val2 = params2.get(key)
        
        if val1 != val2:
            differences[key] = {
                'old': val1,
                'new': val2
            }
    
    return render_template('snapshots/compare.html',
                         snapshot1=snapshot1,
                         snapshot2=snapshot2,
                         differences=differences)


@snapshots_bp.route('/delete/<int:snapshot_id>', methods=['POST'])
@login_required
def delete_snapshot(snapshot_id):
    """Удалить снимок"""
    snapshot = SystemSnapshot.query.get_or_404(snapshot_id)
    system_id = snapshot.system_instance_id
    
    if not current_user.has_role('admin'):
        flash('Недостаточно прав', 'danger')
        return redirect(url_for('snapshots.system_snapshots', system_id=system_id))
    
    db.session.delete(snapshot)
    db.session.commit()
    
    flash('Снимок удален', 'success')
    return redirect(url_for('snapshots.system_snapshots', system_id=system_id))
