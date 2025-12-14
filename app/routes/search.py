from flask import Blueprint, render_template, request, jsonify, url_for
from flask_login import login_required
from sqlalchemy import or_
from app import db
from app.models import SystemInstance, SystemType, Event, ParameterValue, Comment

search_bp = Blueprint('search', __name__, url_prefix='/search')


@search_bp.route('/')
@login_required
def search():
    """Глобальный поиск"""
    query = request.args.get('q', '').strip()
    
    if not query:
        return render_template('search/results.html', results={}, query='')
    
    # Поиск по системам
    systems = SystemInstance.query.join(SystemType).filter(
        or_(
            SystemInstance.serial_number.ilike(f'%{query}%'),
            SystemType.name.ilike(f'%{query}%')
        )
    ).limit(20).all()
    
    # Поиск по событиям
    events = Event.query.filter(
        Event.description.ilike(f'%{query}%')
    ).limit(20).all()
    
    # Поиск по параметрам
    parameter_values = db.session.query(
        ParameterValue, SystemInstance
    ).join(
        SystemInstance
    ).filter(
        ParameterValue.value.ilike(f'%{query}%')
    ).limit(20).all()
    
    # Поиск по комментариям
    comments = Comment.query.filter(
        Comment.content.ilike(f'%{query}%')
    ).limit(20).all()
    
    results = {
        'systems': systems,
        'events': events,
        'parameters': parameter_values,
        'comments': comments,
        'total': len(systems) + len(events) + len(parameter_values) + len(comments)
    }
    
    return render_template('search/results.html', results=results, query=query)


@search_bp.route('/autocomplete')
@login_required
def autocomplete():
    """Автодополнение для поиска"""
    query = request.args.get('q', '').strip()
    
    if len(query) < 2:
        return jsonify([])
    
    # Поиск серийных номеров
    systems = SystemInstance.query.filter(
        SystemInstance.serial_number.ilike(f'%{query}%')
    ).limit(5).all()
    
    # Поиск типов систем
    types = SystemType.query.filter(
        SystemType.name.ilike(f'%{query}%')
    ).limit(5).all()
    
    suggestions = []
    for system in systems:
        suggestions.append({
            'type': 'system',
            'text': system.serial_number,
            'url': url_for('systems.view_system', id=system.id)
        })
    
    for type_obj in types:
        suggestions.append({
            'type': 'system_type',
            'text': type_obj.name,
            'url': url_for('system_types.view_type', id=type_obj.id)
        })
    
    return jsonify(suggestions)


@search_bp.route('/advanced')
@login_required
def advanced_search():
    """Расширенный поиск с фильтрами"""
    from app.forms import SearchForm
    
    form = SearchForm(request.args)
    
    query_obj = SystemInstance.query.join(SystemType)
    
    if form.query.data:
        query_obj = query_obj.filter(
            or_(
                SystemInstance.serial_number.ilike(f'%{form.query.data}%'),
                SystemType.name.ilike(f'%{form.query.data}%')
            )
        )
    
    if form.system_type_id.data:
        query_obj = query_obj.filter(SystemInstance.system_type_id == form.system_type_id.data)
    
    if form.status.data:
        query_obj = query_obj.filter(SystemInstance.status == form.status.data)
    
    if form.date_from.data:
        query_obj = query_obj.filter(SystemInstance.created_at >= form.date_from.data)
    
    if form.date_to.data:
        query_obj = query_obj.filter(SystemInstance.created_at <= form.date_to.data)
    
    page = request.args.get('page', 1, type=int)
    pagination = query_obj.paginate(page=page, per_page=20, error_out=False)
    
    return render_template('search/advanced.html',
                          form=form,
                          pagination=pagination,
                          systems=pagination.items)
