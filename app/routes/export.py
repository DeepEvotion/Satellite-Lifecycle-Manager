from flask import Blueprint, send_file
from flask_login import login_required
from app.routes.auth import role_required
from app.models import User, SystemType, SystemParameter, SystemInstance, ParameterValue, Event, ParameterChangeLog
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from io import BytesIO
from datetime import datetime

export_bp = Blueprint('export', __name__, url_prefix='/export')


def style_header(ws):
    header_font = Font(bold=True, color='FFFFFF')
    header_fill = PatternFill(start_color='2C3E50', end_color='2C3E50', fill_type='solid')
    border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'), bottom=Side(style='thin'))
    
    for cell in ws[1]:
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center')
        cell.border = border


def auto_width(ws):
    for column in ws.columns:
        max_length = max(len(str(cell.value or '')) for cell in column)
        ws.column_dimensions[column[0].column_letter].width = min(max_length + 2, 50)


@export_bp.route('/excel')
@role_required(['admin', 'senior_engineer'])
def export_to_excel():
    wb = Workbook()
    wb.remove(wb.active)
    
    # Пользователи
    ws = wb.create_sheet('Пользователи')
    ws.append(['ID', 'Имя пользователя', 'Роль', 'Дата создания'])
    style_header(ws)
    for u in User.query.all():
        ws.append([u.id, u.username, u.role, u.created_at.strftime('%d.%m.%Y %H:%M') if u.created_at else ''])
    auto_width(ws)
    
    # Виды систем
    ws = wb.create_sheet('Виды систем')
    ws.append(['ID', 'Название', 'Описание', 'Дата создания'])
    style_header(ws)
    for st in SystemType.query.all():
        ws.append([st.id, st.name, st.description or '', st.created_at.strftime('%d.%m.%Y %H:%M') if st.created_at else ''])
    auto_width(ws)
    
    # Параметры
    ws = wb.create_sheet('Параметры видов')
    ws.append(['ID', 'Вид системы', 'Название параметра', 'Тип данных'])
    style_header(ws)
    for p in SystemParameter.query.all():
        ws.append([p.id, p.system_type.name if p.system_type else '', p.name, p.data_type])
    auto_width(ws)
    
    # Экземпляры
    ws = wb.create_sheet('Экземпляры систем')
    ws.append(['ID', 'Серийный номер', 'Вид системы', 'Статус', 'Дата создания'])
    style_header(ws)
    for i in SystemInstance.query.all():
        ws.append([i.id, i.serial_number, i.system_type.name if i.system_type else '', i.status, i.created_at.strftime('%d.%m.%Y %H:%M') if i.created_at else ''])
    auto_width(ws)
    
    # Значения параметров
    ws = wb.create_sheet('Значения параметров')
    ws.append(['ID', 'Серийный номер системы', 'Параметр', 'Значение'])
    style_header(ws)
    for pv in ParameterValue.query.all():
        ws.append([pv.id, pv.system_instance.serial_number if pv.system_instance else '', pv.parameter.name if pv.parameter else '', pv.value or ''])
    auto_width(ws)
    
    # События
    ws = wb.create_sheet('События')
    ws.append(['ID', 'Серийный номер системы', 'Описание', 'Дата/Время', 'Пользователь'])
    style_header(ws)
    for e in Event.query.order_by(Event.timestamp.desc()).all():
        ws.append([e.id, e.system_instance.serial_number if e.system_instance else '', e.description, e.timestamp.strftime('%d.%m.%Y %H:%M') if e.timestamp else '', e.created_by.username if e.created_by else ''])
    auto_width(ws)
    
    # Журнал изменений
    ws = wb.create_sheet('Журнал изменений')
    ws.append(['ID', 'Серийный номер системы', 'Параметр', 'Старое значение', 'Новое значение', 'Дата/Время', 'Пользователь'])
    style_header(ws)
    for log in ParameterChangeLog.query.order_by(ParameterChangeLog.changed_at.desc()).all():
        serial = log.parameter_value.system_instance.serial_number if log.parameter_value and log.parameter_value.system_instance else ''
        param = log.parameter_value.parameter.name if log.parameter_value and log.parameter_value.parameter else ''
        ws.append([log.id, serial, param, log.old_value or '', log.new_value or '', log.changed_at.strftime('%d.%m.%Y %H:%M') if log.changed_at else '', log.changed_by.username if log.changed_by else ''])
    auto_width(ws)
    
    output = BytesIO()
    wb.save(output)
    output.seek(0)
    
    return send_file(output, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', as_attachment=True, download_name=f'satellite_systems_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx')
