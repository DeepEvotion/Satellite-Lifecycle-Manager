"""Маршруты для работы с тегами"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import SystemTag, SystemInstanceTag, SystemInstance

tags_bp = Blueprint('tags', __name__, url_prefix='/tags')


@tags_bp.route('/')
@login_required
def list_tags():
    """Список всех тегов"""
    tags = SystemTag.query.order_by(SystemTag.name).all()
    
    # Подсчитать использование каждого тега
    tag_usage = {}
    for tag in tags:
        count = SystemInstanceTag.query.filter_by(tag_id=tag.id).count()
        tag_usage[tag.id] = count
    
    return render_template('tags/list.html', tags=tags, tag_usage=tag_usage)


@tags_bp.route('/create', methods=['POST'])
@login_required
def create_tag():
    """Создать тег"""
    if not current_user.has_role(['admin', 'senior_engineer']):
        flash('Недостаточно прав', 'danger')
        return redirect(url_for('tags.list_tags'))
    
    name = request.form.get('name')
    color = request.form.get('color', '#6c757d')
    
    if not name:
        flash('Название тега обязательно', 'danger')
        return redirect(url_for('tags.list_tags'))
    
    # Проверить уникальность
    existing = SystemTag.query.filter_by(name=name).first()
    if existing:
        flash('Тег с таким названием уже существует', 'warning')
        return redirect(url_for('tags.list_tags'))
    
    tag = SystemTag(name=name, color=color)
    db.session.add(tag)
    db.session.commit()
    
    flash(f'Тег "{name}" создан', 'success')
    return redirect(url_for('tags.list_tags'))


@tags_bp.route('/<int:tag_id>')
@login_required
def tag_systems(tag_id):
    """Системы с определенным тегом"""
    tag = SystemTag.query.get_or_404(tag_id)
    
    # Получить все системы с этим тегом
    tagged_systems = SystemInstanceTag.query.filter_by(tag_id=tag_id).all()
    systems = [ts.system_instance for ts in tagged_systems]
    
    return render_template('tags/systems.html', tag=tag, systems=systems)


@tags_bp.route('/add/<int:system_id>', methods=['POST'])
@login_required
def add_tag_to_system(system_id):
    """Добавить тег к системе"""
    system = SystemInstance.query.get_or_404(system_id)
    tag_id = request.form.get('tag_id', type=int)
    
    if not tag_id:
        flash('Выберите тег', 'danger')
        return redirect(request.referrer or url_for('systems.detail', system_id=system_id))
    
    # Проверить, не добавлен ли уже
    existing = SystemInstanceTag.query.filter_by(
        system_instance_id=system_id,
        tag_id=tag_id
    ).first()
    
    if existing:
        flash('Тег уже добавлен к системе', 'info')
    else:
        system_tag = SystemInstanceTag(
            system_instance_id=system_id,
            tag_id=tag_id,
            added_by_user_id=current_user.id
        )
        db.session.add(system_tag)
        db.session.commit()
        flash('Тег добавлен', 'success')
    
    return redirect(request.referrer or url_for('systems.detail', system_id=system_id))


@tags_bp.route('/remove/<int:system_id>/<int:tag_id>', methods=['POST'])
@login_required
def remove_tag_from_system(system_id, tag_id):
    """Удалить тег у системы"""
    system_tag = SystemInstanceTag.query.filter_by(
        system_instance_id=system_id,
        tag_id=tag_id
    ).first()
    
    if system_tag:
        db.session.delete(system_tag)
        db.session.commit()
        flash('Тег удален', 'success')
    
    return redirect(request.referrer or url_for('systems.detail', system_id=system_id))


@tags_bp.route('/api/search')
@login_required
def api_search_tags():
    """API: поиск тегов"""
    query = request.args.get('q', '')
    
    if len(query) < 2:
        return jsonify([])
    
    tags = SystemTag.query.filter(SystemTag.name.ilike(f'%{query}%')).limit(10).all()
    
    return jsonify([{
        'id': tag.id,
        'name': tag.name,
        'color': tag.color
    } for tag in tags])
