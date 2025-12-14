from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db
from app.models import WikiPage, WikiRevision
from app.forms import WikiPageForm
import re

wiki_bp = Blueprint('wiki', __name__, url_prefix='/wiki')


@wiki_bp.route('/')
@login_required
def index():
    """Главная страница Wiki"""
    categories = db.session.query(WikiPage.category).distinct().all()
    recent_pages = WikiPage.query.order_by(WikiPage.updated_at.desc()).limit(10).all()
    popular_pages = WikiPage.query.order_by(WikiPage.views_count.desc()).limit(10).all()
    
    return render_template('wiki/index.html',
                          categories=[c[0] for c in categories if c[0]],
                          recent_pages=recent_pages,
                          popular_pages=popular_pages)


@wiki_bp.route('/page/<slug>')
@login_required
def view_page(slug):
    """Просмотр страницы"""
    page = WikiPage.query.filter_by(slug=slug).first_or_404()
    
    # Увеличить счетчик просмотров
    page.views_count += 1
    db.session.commit()
    
    return render_template('wiki/view.html', page=page)


@wiki_bp.route('/new', methods=['GET', 'POST'])
@login_required
def new_page():
    """Создать новую страницу"""
    form = WikiPageForm()
    
    if form.validate_on_submit():
        title = form.title.data
        content = form.content.data
        category = form.category.data
        
        # Создать slug из заголовка
        slug = re.sub(r'[^\w\s-]', '', title.lower())
        slug = re.sub(r'[-\s]+', '-', slug)
        
        if WikiPage.query.filter_by(slug=slug).first():
            flash('Страница с таким названием уже существует', 'error')
            return render_template('wiki/edit.html', form=form, page=None)
        
        page = WikiPage(
            title=title,
            slug=slug,
            content=content,
            category=category,
            created_by_user_id=current_user.id
        )
        db.session.add(page)
        db.session.flush()
        
        # Создать первую ревизию
        revision = WikiRevision(
            page_id=page.id,
            content=content,
            comment='Создание страницы',
            created_by_user_id=current_user.id
        )
        db.session.add(revision)
        db.session.commit()
        
        flash('Страница создана', 'success')
        return redirect(url_for('wiki.view_page', slug=slug))
    
    return render_template('wiki/edit.html', form=form, page=None)


@wiki_bp.route('/page/<slug>/edit', methods=['GET', 'POST'])
@login_required
def edit_page(slug):
    """Редактировать страницу"""
    page = WikiPage.query.filter_by(slug=slug).first_or_404()
    form = WikiPageForm(obj=page)
    
    if form.validate_on_submit():
        new_content = form.content.data
        comment = form.comment.data or 'Обновление страницы'
        
        # Создать ревизию
        revision = WikiRevision(
            page_id=page.id,
            content=page.content,  # Сохранить старую версию
            comment=comment,
            created_by_user_id=current_user.id
        )
        db.session.add(revision)
        
        # Обновить страницу
        page.content = new_content
        page.title = form.title.data
        page.category = form.category.data
        
        db.session.commit()
        
        flash('Страница обновлена', 'success')
        return redirect(url_for('wiki.view_page', slug=slug))
    
    return render_template('wiki/edit.html', form=form, page=page)


@wiki_bp.route('/page/<slug>/history')
@login_required
def page_history(slug):
    """История изменений страницы"""
    page = WikiPage.query.filter_by(slug=slug).first_or_404()
    return render_template('wiki/history.html', page=page)


@wiki_bp.route('/search')
@login_required
def search():
    """Поиск по Wiki"""
    query = request.args.get('q', '')
    
    if not query:
        return render_template('wiki/search.html', results=[], query='')
    
    results = WikiPage.query.filter(
        db.or_(
            WikiPage.title.ilike(f'%{query}%'),
            WikiPage.content.ilike(f'%{query}%')
        )
    ).all()
    
    return render_template('wiki/search.html', results=results, query=query)


@wiki_bp.route('/category/<category>')
@login_required
def category(category):
    """Страницы категории"""
    pages = WikiPage.query.filter_by(category=category).all()
    return render_template('wiki/category.html', category=category, pages=pages)
