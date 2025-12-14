from flask import Blueprint, render_template, jsonify, request
from flask_login import login_required
from app import db
from app.models import SystemInstance, SystemType
from app.routes.auth import role_required
from app.ml.predictive import (
    SystemHealthPredictor, AnomalyDetector, MaintenanceRecommender,
    SystemClusterer, PerformanceAnalyzer
)

ml_bp = Blueprint('ml', __name__, url_prefix='/ml')


@ml_bp.route('/dashboard')
@login_required
def ml_dashboard():
    """ML дашборд с реальными предсказаниями"""
    total_systems = SystemInstance.query.count()
    
    # РЕАЛЬНЫЕ предсказания
    predictor = SystemHealthPredictor()
    systems = SystemInstance.query.filter(
        SystemInstance.status.in_(['production', 'testing', 'operational'])
    ).limit(50).all()
    
    high_risk_systems = []
    for system in systems:
        prob = predictor.predict_failure_probability(system)
        if prob > 0.5:
            high_risk_systems.append({
                'system': system,
                'probability': prob
            })
    
    # Сортировать по вероятности
    high_risk_systems.sort(key=lambda x: x['probability'], reverse=True)
    high_risk_systems = high_risk_systems[:10]  # Топ-10
    
    # РЕАЛЬНОЕ обнаружение аномалий
    detector = AnomalyDetector()
    all_systems = SystemInstance.query.limit(100).all()
    anomalies = detector.detect_anomalies(all_systems)
    
    return render_template('ml/dashboard.html',
                          total_systems=total_systems,
                          high_risk_systems=high_risk_systems,
                          anomalies=anomalies)


@ml_bp.route('/health-predictions')
@login_required
def health_predictions():
    """Показать предсказания здоровья систем - РЕАЛЬНЫЕ"""
    predictor = SystemHealthPredictor()
    systems = SystemInstance.query.all()
    predictions = []
    
    for system in systems:
        prob = predictor.predict_failure_probability(system)
        risk_level, badge_class = predictor.get_risk_level(prob)
        
        predictions.append({
            'system': system,
            'probability': prob,
            'risk_level': risk_level,
            'badge_class': badge_class
        })
    
    # Сортировать по вероятности
    predictions.sort(key=lambda x: x['probability'], reverse=True)
    
    return render_template('ml/health_predictions.html', predictions=predictions)


@ml_bp.route('/anomalies')
@login_required
def detect_anomalies():
    """Обнаружить аномальные системы - РЕАЛЬНО"""
    detector = AnomalyDetector()
    systems = SystemInstance.query.all()
    
    anomalies = detector.detect_anomalies(systems)
    
    return render_template('ml/anomalies.html', anomalies=anomalies)


@ml_bp.route('/recommendations/<int:system_id>')
@login_required
def get_recommendations(system_id):
    """Получить рекомендации для системы - РЕАЛЬНЫЕ"""
    system = SystemInstance.query.get_or_404(system_id)
    recommender = MaintenanceRecommender()
    
    recommendations = recommender.get_recommendations(system)
    
    return jsonify(recommendations)


@ml_bp.route('/clusters')
@login_required
def view_clusters():
    """Показать кластеры систем - РЕАЛЬНЫЕ"""
    clusterer = SystemClusterer(n_clusters=5)
    systems = SystemInstance.query.all()
    
    clusters = clusterer.cluster_systems(systems)
    
    return render_template('ml/clusters.html', clusters=clusters)


@ml_bp.route('/train-model', methods=['POST'])
@role_required('admin')
def train_model():
    """Обучить модель предсказания - РЕАЛЬНО"""
    predictor = SystemHealthPredictor()
    systems = SystemInstance.query.all()
    
    if len(systems) < 5:
        return jsonify({
            'success': False,
            'message': 'Недостаточно данных для обучения (минимум 5 систем)'
        })
    
    try:
        results = predictor.train(systems)
        return jsonify({
            'success': True,
            'accuracy': results['accuracy'],
            'message': results['message']
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Ошибка обучения: {str(e)}'
        })


@ml_bp.route('/performance/<int:system_id>')
@login_required
def system_performance(system_id):
    """Анализ производительности системы - РЕАЛЬНО"""
    system = SystemInstance.query.get_or_404(system_id)
    analyzer = PerformanceAnalyzer()
    
    analysis = analyzer.analyze_system_performance(system)
    
    return jsonify(analysis)


@ml_bp.route('/feature-importance')
@login_required
def feature_importance():
    """Важность признаков модели"""
    predictor = SystemHealthPredictor()
    importance = predictor.get_feature_importance()
    
    return jsonify(importance)
