from flask import Blueprint, request, flash, redirect, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import Comment, SystemInstance, Event
from app.forms import CommentForm

comments_bp = Blueprint('comments', __name__, url_prefix='/comments')


@comments_bp.route('/add', methods=['POST'])
@login_required
def add_comment():
    """Добавить комментарий"""
    form = CommentForm()
    
    if form.validate_on_submit():
        content = form.content.data
        system_id = request.form.get('system_id', type=int)
        event_id = request.form.get('event_id', type=int)
        parent_id = request.form.get('parent_id', type=int)
        
        comment = Comment(
            content=content,
            author_id=current_user.id,
            system_instance_id=system_id,
            event_id=event_id,
            parent_comment_id=parent_id
        )
        db.session.add(comment)
        db.session.commit()
        
        flash('Комментарий добавлен', 'success')
    else:
        flash('Ошибка добавления комментария', 'error')
    
    return redirect(request.referrer or url_for('main.index'))


@comments_bp.route('/<int:id>/edit', methods=['POST'])
@login_required
def edit_comment(id):
    """Редактировать комментарий"""
    comment = Comment.query.get_or_404(id)
    
    if not comment.can_edit(current_user):
        flash('Вы не можете редактировать этот комментарий', 'error')
        return redirect(request.referrer)
    
    form = CommentForm()
    if form.validate_on_submit():
        comment.content = form.content.data
        comment.is_edited = True
        db.session.commit()
        
        flash('Комментарий обновлен', 'success')
    
    return redirect(request.referrer or url_for('main.index'))


@comments_bp.route('/<int:id>/delete', methods=['POST'])
@login_required
def delete_comment(id):
    """Удалить комментарий"""
    comment = Comment.query.get_or_404(id)
    
    if comment.author_id != current_user.id and not current_user.has_role('admin'):
        flash('Вы не можете удалить этот комментарий', 'error')
        return redirect(request.referrer)
    
    db.session.delete(comment)
    db.session.commit()
    
    flash('Комментарий удален', 'success')
    return redirect(request.referrer or url_for('main.index'))
