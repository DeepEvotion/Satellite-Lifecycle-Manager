from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required
from app import db
from app.models import SystemType, SystemParameter
from app.routes.auth import role_required

system_types_bp = Blueprint('system_types', __name__, url_prefix='/system-types')


@system_types_bp.route('/')
@login_required
def list_types():
    system_types = SystemType.query.order_by(SystemType.name).all()
    return render_template('system_types/list.html', system_types=system_types)


@system_types_bp.route('/new', methods=['GET', 'POST'])
@role_required(['admin', 'senior_engineer'])
def new_type():
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        
        if SystemType.query.filter_by(name=name).first():
            flash('Вид системы с таким названием уже существует', 'error')
            return render_template('system_types/new.html')
        
        system_type = SystemType(name=name, description=description)
        db.session.add(system_type)
        db.session.flush()
        
        param_names = request.form.getlist('param_name[]')
        param_types = request.form.getlist('param_type[]')
        
        for pname, ptype in zip(param_names, param_types):
            if pname.strip():
                param = SystemParameter(system_type_id=system_type.id, name=pname.strip(), data_type=ptype or 'string')
                db.session.add(param)
        
        db.session.commit()
        flash('Вид системы успешно создан', 'success')
        return redirect(url_for('system_types.view_type', id=system_type.id))
    
    return render_template('system_types/new.html')


@system_types_bp.route('/<int:id>')
@login_required
def view_type(id):
    system_type = SystemType.query.get_or_404(id)
    return render_template('system_types/view.html', system_type=system_type)
