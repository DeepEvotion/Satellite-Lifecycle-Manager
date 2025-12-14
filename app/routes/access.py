"""Маршруты для управления правами доступа"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import (SystemAccess, UserGroup, UserGroupMember, SystemInstance, 
                        User, AuditLog)
from datetime import datetime, timedelta
from functools import wraps

access_bp = Blueprint('access', __name__, url_prefix='/access')


def admin_required(f):
    """Декоратор для проверки прав администратора"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Требуются права администратора', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated_function


# ============================================
# ГРУППЫ ПОЛЬЗОВАТЕЛЕЙ
# ============================================

@access_bp.route('/groups')
@login_required
@admin_required
def groups_list():
    """Список групп пользователей"""
    groups = UserGroup.query.order_by(UserGroup.name).all()
    return render_template('access/groups_list.html', groups=groups)


@access_bp.route('/groups/create', methods=['GET', 'POST'])
@login_required
@admin_required
def create_group():
    """Создать группу"""
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        
        if not name:
            flash('Название группы обязательно', 'danger')
            return redirect(request.url)
        
        # Проверить уникальность
        existing = UserGroup.query.filter_by(name=name).first()
        if existing:
            flash('Группа с таким названием уже существует', 'danger')
            return redirect(request.url)
        
        group = UserGroup(
            name=name,
            description=description,
            created_by_user_id=current_user.id
        )
        db.session.add(group)
        db.session.commit()
        
        flash(f'Группа "{name}" создана', 'success')
        return redirect(url_for('access.groups_list'))
    
    return render_template('access/create_group.html')


@access_bp.route('/groups/<int:group_id>')
@login_required
@admin_required
def group_detail(group_id):
    """Детали группы"""
    group = UserGroup.query.get_or_404(group_id)
    members = UserGroupMember.query.filter_by(group_id=group_id).all()
    all_users = User.query.order_by(User.username).all()
    
    return render_template('access/group_detail.html', 
                         group=group, members=members, all_users=all_users)


@access_bp.route('/groups/<int:group_id>/add-member', methods=['POST'])
@login_required
@admin_required
def add_group_member(group_id):
    """Добавить пользователя в группу"""
    group = UserGroup.query.get_or_404(group_id)
    user_id = request.form.get('user_id', type=int)
    
    if not user_id:
        flash('Выберите пользователя', 'danger')
        return redirect(url_for('access.group_detail', group_id=group_id))
    
    # Проверить, не добавлен ли уже
    existing = UserGroupMember.query.filter_by(
        group_id=group_id, user_id=user_id
    ).first()
    
    if existing:
        flash('Пользователь уже в группе', 'warning')
        return redirect(url_for('access.group_detail', group_id=group_id))
    
    member = UserGroupMember(
        group_id=group_id,
        user_id=user_id,
        added_by_user_id=current_user.id
    )
    db.session.add(member)
    db.session.commit()
    
    flash('Пользователь добавлен в группу', 'success')
    return redirect(url_for('access.group_detail', group_id=group_id))


@access_bp.route('/groups/<int:group_id>/remove-member/<int:member_id>', methods=['POST'])
@login_required
@admin_required
def remove_group_member(group_id, member_id):
    """Удалить пользователя из группы"""
    member = UserGroupMember.query.get_or_404(member_id)
    
    if member.group_id != group_id:
        flash('Ошибка удаления', 'danger')
        return redirect(url_for('access.groups_list'))
    
    db.session.delete(member)
    db.session.commit()
    
    flash('Пользователь удален из группы', 'success')
    return redirect(url_for('access.group_detail', group_id=group_id))


# ============================================
# ПРАВА ДОСТУПА К СИСТЕМАМ
# ============================================

@access_bp.route('/systems/<int:system_id>/permissions')
@login_required
def system_permissions(system_id):
    """Управление правами доступа к системе"""
    system = SystemInstance.query.get_or_404(system_id)
    
    # Проверить права
    if current_user.role != 'admin' and not current_user.can_access_system(system, 'admin'):
        flash('Недостаточно прав', 'danger')
        return redirect(url_for('systems.detail', system_id=system_id))
    
    # Получить все права доступа
    accesses = SystemAccess.query.filter_by(system_instance_id=system_id).all()
    all_users = User.query.order_by(User.username).all()
    all_groups = UserGroup.query.order_by(UserGroup.name).all()
    
    return render_template('access/system_permissions.html',
                         system=system, accesses=accesses,
                         all_users=all_users, all_groups=all_groups)


@access_bp.route('/systems/<int:system_id>/grant-access', methods=['POST'])
@login_required
def grant_system_access(system_id):
    """Предоставить доступ к системе"""
    system = SystemInstance.query.get_or_404(system_id)
    
    # Проверить права
    if current_user.role != 'admin' and not current_user.can_access_system(system, 'admin'):
        flash('Недостаточно прав', 'danger')
        return redirect(url_for('systems.detail', system_id=system_id))
    
    user_id = request.form.get('user_id', type=int)
    group_id = request.form.get('group_id', type=int)
    access_level = request.form.get('access_level', 'read')
    expires_days = request.form.get('expires_days', type=int)
    
    if not user_id and not group_id:
        flash('Выберите пользователя или группу', 'danger')
        return redirect(url_for('access.system_permissions', system_id=system_id))
    
    # Вычислить дату истечения
    expires_at = None
    if expires_days and expires_days > 0:
        expires_at = datetime.utcnow() + timedelta(days=expires_days)
    
    # Проверить существующий доступ
    existing = SystemAccess.query.filter_by(
        system_instance_id=system_id,
        user_id=user_id,
        group_id=group_id
    ).first()
    
    if existing:
        # Обновить существующий
        existing.access_level = access_level
        existing.expires_at = expires_at
        existing.granted_by_user_id = current_user.id
        existing.granted_at = datetime.utcnow()
    else:
        # Создать новый
        access = SystemAccess(
            system_instance_id=system_id,
            user_id=user_id,
            group_id=group_id,
            access_level=access_level,
            expires_at=expires_at,
            granted_by_user_id=current_user.id
        )
        db.session.add(access)
    
    db.session.commit()
    flash('Доступ предоставлен', 'success')
    return redirect(url_for('access.system_permissions', system_id=system_id))


@access_bp.route('/systems/<int:system_id>/revoke-access/<int:access_id>', methods=['POST'])
@login_required
def revoke_system_access(system_id, access_id):
    """Отозвать доступ к системе"""
    system = SystemInstance.query.get_or_404(system_id)
    access = SystemAccess.query.get_or_404(access_id)
    
    # Проверить права
    if current_user.role != 'admin' and not current_user.can_access_system(system, 'admin'):
        flash('Недостаточно прав', 'danger')
        return redirect(url_for('systems.detail', system_id=system_id))
    
    if access.system_instance_id != system_id:
        flash('Ошибка отзыва доступа', 'danger')
        return redirect(url_for('access.system_permissions', system_id=system_id))
    
    db.session.delete(access)
    db.session.commit()
    
    flash('Доступ отозван', 'success')
    return redirect(url_for('access.system_permissions', system_id=system_id))


# ============================================
# API ДЛЯ ПРОВЕРКИ ДОСТУПА
# ============================================

@access_bp.route('/api/check-access/<int:system_id>')
@login_required
def api_check_access(system_id):
    """API для проверки доступа к системе"""
    system = SystemInstance.query.get_or_404(system_id)
    
    has_read = current_user.can_access_system(system, 'read')
    has_write = current_user.can_access_system(system, 'write')
    has_admin = current_user.can_access_system(system, 'admin')
    
    return jsonify({
        'has_read': has_read,
        'has_write': has_write,
        'has_admin': has_admin
    })
