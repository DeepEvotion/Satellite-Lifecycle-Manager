import os
import gc
import time
from flask import Blueprint, render_template, request, flash, redirect, url_for, current_app
from werkzeug.utils import secure_filename
from app import db
from app.models import SystemType, SystemParameter, SystemInstance, ParameterValue, Event, User
from app.routes.auth import role_required
import pandas as pd

import_bp = Blueprint('import_data', __name__, url_prefix='/import')


def get_temp_folder():
    temp_folder = os.path.join(current_app.root_path, '..', 'temp')
    if not os.path.exists(temp_folder):
        os.makedirs(temp_folder)
    return temp_folder


@import_bp.route('/', methods=['GET', 'POST'])
@role_required(['admin'])
def import_excel():
    if request.method == 'POST':
        if 'file' not in request.files or request.files['file'].filename == '':
            flash('Файл не выбран', 'error')
            return redirect(url_for('import_data.import_excel'))
        
        file = request.files['file']
        if not file.filename.endswith(('.xlsx', '.xls')):
            flash('Поддерживаются только файлы Excel', 'error')
            return redirect(url_for('import_data.import_excel'))
        
        filename = secure_filename(file.filename)
        file_path = os.path.join(get_temp_folder(), filename)
        file.save(file_path)
        
        try:
            results = process_import(file_path)
            flash(f'Импорт завершён: {results}', 'success')
        except Exception as e:
            flash(f'Ошибка импорта: {str(e)}', 'error')
        finally:
            gc.collect()
            time.sleep(0.1)
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
            except:
                pass
        
        return redirect(url_for('import_data.import_excel'))
    
    return render_template('import/index.html')


def process_import(file_path):
    results = []
    xl = pd.ExcelFile(file_path)
    sheets = xl.sheet_names.copy()
    
    data = {}
    for sheet in ['Виды систем', 'Параметры видов', 'Экземпляры систем', 'Значения параметров', 'События']:
        if sheet in sheets:
            data[sheet] = pd.read_excel(xl, sheet)
    xl.close()
    
    if 'Виды систем' in data:
        count = 0
        for _, row in data['Виды систем'].iterrows():
            name = str(row.get('Название', '')).strip()
            if name and name != 'nan' and not SystemType.query.filter_by(name=name).first():
                db.session.add(SystemType(name=name, description=str(row.get('Описание', '')) if pd.notna(row.get('Описание')) else ''))
                count += 1
        db.session.commit()
        results.append(f'Виды: {count}')
    
    if 'Параметры видов' in data:
        count = 0
        for _, row in data['Параметры видов'].iterrows():
            type_name = str(row.get('Вид системы', '')).strip()
            param_name = str(row.get('Название параметра', '')).strip()
            if type_name and type_name != 'nan' and param_name and param_name != 'nan':
                st = SystemType.query.filter_by(name=type_name).first()
                if st and not SystemParameter.query.filter_by(system_type_id=st.id, name=param_name).first():
                    db.session.add(SystemParameter(system_type_id=st.id, name=param_name, data_type=str(row.get('Тип данных', 'string')) if pd.notna(row.get('Тип данных')) else 'string'))
                    count += 1
        db.session.commit()
        results.append(f'Параметры: {count}')
    
    if 'Экземпляры систем' in data:
        count = 0
        for _, row in data['Экземпляры систем'].iterrows():
            serial = str(row.get('Серийный номер', '')).strip()
            type_name = str(row.get('Вид системы', '')).strip()
            if serial and serial != 'nan' and type_name and type_name != 'nan':
                st = SystemType.query.filter_by(name=type_name).first()
                if st and not SystemInstance.query.filter_by(serial_number=serial).first():
                    db.session.add(SystemInstance(serial_number=serial, system_type_id=st.id, status=str(row.get('Статус', 'active')) if pd.notna(row.get('Статус')) else 'active'))
                    count += 1
        db.session.commit()
        results.append(f'Системы: {count}')
    
    if 'Значения параметров' in data:
        count = 0
        for _, row in data['Значения параметров'].iterrows():
            serial = str(row.get('Серийный номер системы', '')).strip()
            param_name = str(row.get('Параметр', '')).strip()
            value = str(row.get('Значение', '')) if pd.notna(row.get('Значение')) else ''
            if serial and serial != 'nan' and param_name and param_name != 'nan':
                inst = SystemInstance.query.filter_by(serial_number=serial).first()
                if inst:
                    param = SystemParameter.query.filter_by(system_type_id=inst.system_type_id, name=param_name).first()
                    if param:
                        existing = ParameterValue.query.filter_by(system_instance_id=inst.id, system_parameter_id=param.id).first()
                        if existing:
                            existing.value = value
                        else:
                            db.session.add(ParameterValue(system_instance_id=inst.id, system_parameter_id=param.id, value=value))
                            count += 1
        db.session.commit()
        results.append(f'Значения: {count}')
    
    if 'События' in data:
        count = 0
        admin = User.query.filter_by(role='admin').first()
        if admin:
            for _, row in data['События'].iterrows():
                serial = str(row.get('Серийный номер системы', '')).strip()
                desc = str(row.get('Описание', '')).strip()
                if serial and serial != 'nan' and desc and desc != 'nan':
                    inst = SystemInstance.query.filter_by(serial_number=serial).first()
                    if inst:
                        db.session.add(Event(system_instance_id=inst.id, created_by_user_id=admin.id, description=f'[Импорт] {desc}'))
                        count += 1
            db.session.commit()
        results.append(f'События: {count}')
    
    return ', '.join(results) if results else 'Нет данных'
