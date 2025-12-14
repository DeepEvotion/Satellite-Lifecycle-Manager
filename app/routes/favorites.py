"""Маршруты для избранного и истории просмотров"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import UserFavorite, ViewHistory, SystemInstance
from datetime import datetime
from sqlalchemy import desc

favorites_bp = Blueprint('favorites', __name__, url_prefix='/favorites')


@favorites_bp.route('/')
@login_required
def list_favorites():
    """Список избранных систем"""
    favorites = UserFavorite.query.filter_by(user_id=current_user.id).order_by(desc(UserFavorite.added_at)).all()
    return render_template('favorites/list.html', favorites=favorites)


@favorites_bp.route('/add/<int:system_id>', methods=['POST'])
@login_required
def add_favorite(system_id):
    """Добавить в избранное"""
    system = SystemInstance.query.get_or_404(system_id)
    
    # Проверить, не добавлено ли уже
    existing = UserFavorite.query.filter_by(
        user_id=current_user.id,
        system_instance_id=system_id
    ).first()
    
    if existing:
        flash('Система уже в избранном', 'info')
    else:
        favorite = UserFavorite(
            user_id=current_user.id,
            system_instance_id=system_id,
            notes=request.form.get('notes', '')
        )
        db.session.add(favorite)
        db.session.commit()
        flash('Добавлено в избранное', 'success')
    
    return redirect(request.referrer or url_for('systems.detail', system_id=system_id))


@favorites_bp.route('/remove/<int:system_id>', methods=['POST'])
@login_required
def remove_favorite(system_id):
    """Удалить из избранного"""
    favorite = UserFavorite.query.filter_by(
        user_id=current_user.id,
        system_instance_id=system_id
    ).first()
    
    if favorite:
        db.session.delete(favorite)
        db.session.commit()
        flash('Удалено из избранного', 'success')
    
    return redirect(request.referrer or url_for('favorites.list_favorites'))


@favorites_bp.route('/history')
@login_required
def view_history():
    """История просмотров"""
    # Получить последние 50 просмотров
    history = ViewHistory.query.filter_by(user_id=current_user.id)\
        .order_by(desc(ViewHistory.viewed_at))\
        .limit(50).all()
    
    return render_template('favorites/history.html', history=history)


@favorites_bp.route('/api/is-favorite/<int:system_id>')
@login_required
def api_is_favorite(system_id):
    """API: проверить, в избранном ли система"""
    favorite = UserFavorite.query.filter_by(
        user_id=current_user.id,
        system_instance_id=system_id
    ).first()
    
    return jsonify({'is_favorite': favorite is not None})


def track_view(system_id, user_id):
    """Записать просмотр системы"""
    view = ViewHistory(
        user_id=user_id,
        system_instance_id=system_id
    )
    db.session.add(view)
    db.session.commit()
