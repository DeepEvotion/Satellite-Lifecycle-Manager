from datetime import datetime, timedelta
from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required
from sqlalchemy import func, extract
from app import db
from app.models import SystemType, SystemInstance, Event, User, ParameterValue, SystemParameter

analytics_bp = Blueprint('analytics', __name__, url_prefix='/analytics')


@analytics_bp.route('/')
@login_required
def dashboard():
    """Расширенная аналитическая панель"""
    return render_template('analytics/dashboard.html')


@analytics_bp.route('/trends')
@login_required
def trends():
    """Анализ трендов"""
    period = request.args.get('period', '30')  # дни
    days = int(period)
    
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)
    
    # Тренд создания систем
    systems_trend = db.session.query(
        func.date(SystemInstance.created_at).label('date'),
        func.count(SystemInstance.id).label('count')
    ).filter(
        SystemInstance.created_at >= start_date
    ).group_by(
        func.date(SystemInstance.created_at)
    ).order_by('date').all()
    
    # Тренд событий
    events_trend = db.session.query(
        func.date(Event.timestamp).label('date'),
        func.count(Event.id).label('count')
    ).filter(
        Event.timestamp >= start_date
    ).group_by(
        func.date(Event.timestamp)
    ).order_by('date').all()
    
    # Тренд по статусам
    status_trend = db.session.query(
        func.date(SystemInstance.created_at).label('date'),
        SystemInstance.status,
        func.count(SystemInstance.id).label('count')
    ).filter(
        SystemInstance.created_at >= start_date
    ).group_by(
        func.date(SystemInstance.created_at),
        SystemInstance.status
    ).order_by('date').all()
    
    return render_template('analytics/trends.html',
                         systems_trend=systems_trend,
                         events_trend=events_trend,
                         status_trend=status_trend,
                         period=period)


@analytics_bp.route('/comparison')
@login_required
def comparison():
    """Сравнение периодов"""
    # Текущий период (последние 30 дней)
    current_end = datetime.utcnow()
    current_start = current_end - timedelta(days=30)
    
    # Предыдущий период (30 дней до текущего)
    previous_end = current_start
    previous_start = previous_end - timedelta(days=30)
    
    # Статистика текущего периода
    current_stats = {
        'systems_created': SystemInstance.query.filter(
            SystemInstance.created_at.between(current_start, current_end)
        ).count(),
        'events_created': Event.query.filter(
            Event.timestamp.between(current_start, current_end)
        ).count(),
        'active_systems': SystemInstance.query.filter(
            SystemInstance.status == 'active',
            SystemInstance.created_at <= current_end
        ).count()
    }
    
    # Статистика предыдущего периода
    previous_stats = {
        'systems_created': SystemInstance.query.filter(
            SystemInstance.created_at.between(previous_start, previous_end)
        ).count(),
        'events_created': Event.query.filter(
            Event.timestamp.between(previous_start, previous_end)
        ).count(),
        'active_systems': SystemInstance.query.filter(
            SystemInstance.status == 'active',
            SystemInstance.created_at <= previous_end
        ).count()
    }
    
    # Вычисляем изменения в процентах
    changes = {}
    for key in current_stats:
        if previous_stats[key] > 0:
            change = ((current_stats[key] - previous_stats[key]) / previous_stats[key]) * 100
        else:
            change = 100 if current_stats[key] > 0 else 0
        changes[key] = round(change, 1)
    
    return render_template('analytics/comparison.html',
                         current_stats=current_stats,
                         previous_stats=previous_stats,
                         changes=changes)


@analytics_bp.route('/performance')
@login_required
def performance():
    """Анализ производительности систем"""
    # Системы с наибольшим количеством событий
    top_systems = db.session.query(
        SystemInstance.serial_number,
        SystemInstance.status,
        func.count(Event.id).label('events_count')
    ).outerjoin(Event).group_by(
        SystemInstance.id
    ).order_by(
        func.count(Event.id).desc()
    ).limit(10).all()
    
    # Среднее время между событиями для каждой системы
    system_intervals = []
    for system in SystemInstance.query.all():
        events = Event.query.filter_by(
            system_instance_id=system.id
        ).order_by(Event.timestamp).all()
        
        if len(events) > 1:
            intervals = []
            for i in range(1, len(events)):
                interval = (events[i].timestamp - events[i-1].timestamp).total_seconds() / 3600  # часы
                intervals.append(interval)
            
            avg_interval = sum(intervals) / len(intervals) if intervals else 0
            system_intervals.append({
                'system': system.serial_number,
                'avg_interval_hours': round(avg_interval, 2),
                'events_count': len(events)
            })
    
    # Сортируем по среднему интервалу
    system_intervals.sort(key=lambda x: x['avg_interval_hours'])
    
    return render_template('analytics/performance.html',
                         top_systems=top_systems,
                         system_intervals=system_intervals[:20])


@analytics_bp.route('/parameters')
@login_required
def parameters_analysis():
    """Анализ параметров систем"""
    # Получаем все параметры с их значениями
    parameters_data = db.session.query(
        SystemParameter.name,
        SystemParameter.data_type,
        func.count(ParameterValue.id).label('values_count'),
        func.avg(func.cast(ParameterValue.value, db.Float)).label('avg_value')
    ).outerjoin(ParameterValue).group_by(
        SystemParameter.id
    ).all()
    
    # Анализ корреляций между параметрами
    correlations = []
    numeric_params = [p for p in parameters_data if p.data_type in ['number', 'float']]
    
    for i, param1 in enumerate(numeric_params):
        for param2 in numeric_params[i+1:]:
            # Получаем значения параметров для одних и тех же систем
            values1 = db.session.query(ParameterValue.value).join(
                SystemParameter
            ).filter(SystemParameter.name == param1.name).all()
            
            values2 = db.session.query(ParameterValue.value).join(
                SystemParameter
            ).filter(SystemParameter.name == param2.name).all()
            
            if len(values1) > 1 and len(values2) > 1:
                try:
                    import numpy as np
                    v1 = [float(v[0]) for v in values1 if v[0].replace('.', '').isdigit()]
                    v2 = [float(v[0]) for v in values2 if v[0].replace('.', '').isdigit()]
                    
                    if len(v1) > 1 and len(v2) > 1:
                        correlation = np.corrcoef(v1[:min(len(v1), len(v2))], 
                                               v2[:min(len(v1), len(v2))])[0, 1]
                        if not np.isnan(correlation):
                            correlations.append({
                                'param1': param1.name,
                                'param2': param2.name,
                                'correlation': round(correlation, 3)
                            })
                except:
                    pass
    
    # Сортируем корреляции по абсолютному значению
    correlations.sort(key=lambda x: abs(x['correlation']), reverse=True)
    
    return render_template('analytics/parameters.html',
                         parameters_data=parameters_data,
                         correlations=correlations[:10])


@analytics_bp.route('/api/chart-data/<chart_type>')
@login_required
def chart_data(chart_type):
    """API для получения данных графиков"""
    if chart_type == 'systems_by_month':
        # Системы по месяцам за последний год
        data = db.session.query(
            extract('year', SystemInstance.created_at).label('year'),
            extract('month', SystemInstance.created_at).label('month'),
            func.count(SystemInstance.id).label('count')
        ).filter(
            SystemInstance.created_at >= datetime.utcnow() - timedelta(days=365)
        ).group_by(
            extract('year', SystemInstance.created_at),
            extract('month', SystemInstance.created_at)
        ).order_by('year', 'month').all()
        
        return jsonify([{
            'period': f"{int(row.year)}-{int(row.month):02d}",
            'count': row.count
        } for row in data])
    
    elif chart_type == 'events_by_day':
        # События по дням за последние 30 дней
        start_date = datetime.utcnow() - timedelta(days=30)
        data = db.session.query(
            func.date(Event.timestamp).label('date'),
            func.count(Event.id).label('count')
        ).filter(
            Event.timestamp >= start_date
        ).group_by(
            func.date(Event.timestamp)
        ).order_by('date').all()
        
        return jsonify([{
            'date': row.date.strftime('%Y-%m-%d'),
            'count': row.count
        } for row in data])
    
    elif chart_type == 'status_distribution':
        # Распределение по статусам
        data = db.session.query(
            SystemInstance.status,
            func.count(SystemInstance.id).label('count')
        ).group_by(SystemInstance.status).all()
        
        return jsonify([{
            'status': row.status,
            'count': row.count
        } for row in data])
    
    return jsonify({'error': 'Unknown chart type'}), 400


@analytics_bp.route('/export/<format>')
@login_required
def export_analytics(format):
    """Экспорт аналитики в различных форматах"""
    if format == 'pdf':
        # Генерация PDF отчета
        from reportlab.pdfgen import canvas
        from reportlab.lib.pagesizes import letter
        from io import BytesIO
        
        buffer = BytesIO()
        p = canvas.Canvas(buffer, pagesize=letter)
        
        # Заголовок
        p.setFont("Helvetica-Bold", 16)
        p.drawString(100, 750, "Satellite Lifecycle Analytics Report")
        
        # Статистика
        p.setFont("Helvetica", 12)
        y_position = 700
        
        stats = {
            'Total Systems': SystemInstance.query.count(),
            'Total Events': Event.query.count(),
            'Active Systems': SystemInstance.query.filter_by(status='active').count(),
            'System Types': SystemType.query.count()
        }
        
        for key, value in stats.items():
            p.drawString(100, y_position, f"{key}: {value}")
            y_position -= 20
        
        p.showPage()
        p.save()
        
        buffer.seek(0)
        
        from flask import Response
        return Response(
            buffer.getvalue(),
            mimetype='application/pdf',
            headers={'Content-Disposition': 'attachment; filename=analytics_report.pdf'}
        )
    
    return jsonify({'error': 'Unsupported format'}), 400