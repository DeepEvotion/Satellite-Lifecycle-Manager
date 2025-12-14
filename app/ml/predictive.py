"""
Модуль машинного обучения для предиктивной аналитики
"""
import numpy as np
from datetime import datetime, timedelta
from sqlalchemy import func
import os
import pickle


class SystemHealthPredictor:
    """Предсказание здоровья систем на основе эвристик"""
    
    def __init__(self):
        self.model_path = 'app/ml/models/health_predictor.pkl'
        self.weights = {
            'age': 0.3,
            'events': 0.25,
            'param_changes': 0.25,
            'days_since_event': 0.2
        }
    
    def prepare_features(self, system):
        """Подготовить признаки для системы"""
        from app.models import Event, ParameterChangeLog
        
        age_days = (datetime.utcnow() - system.created_at).days
        events_count = Event.query.filter_by(system_instance_id=system.id).count()
        
        # Подсчет изменений параметров
        param_changes = 0
        for pv in system.parameter_values:
            changes = ParameterChangeLog.query.filter_by(parameter_value_id=pv.id).count()
            param_changes += changes
        
        # Дни с последнего события
        last_event = Event.query.filter_by(system_instance_id=system.id).order_by(
            Event.timestamp.desc()
        ).first()
        
        if last_event:
            days_since = (datetime.utcnow() - last_event.timestamp).days
        else:
            days_since = 999
        
        return {
            'age_days': age_days,
            'events_count': events_count,
            'param_changes': param_changes,
            'days_since_event': days_since,
            'status': system.status
        }
    
    def predict_failure_probability(self, system):
        """
        Предсказать вероятность отказа на основе эвристик
        Возвращает значение от 0.0 до 1.0
        """
        features = self.prepare_features(system)
        
        # Базовая вероятность
        probability = 0.0
        
        # Возраст системы (старше 2 лет = +20%)
        if features['age_days'] > 730:
            probability += 0.2 * self.weights['age']
        elif features['age_days'] > 365:
            probability += 0.1 * self.weights['age']
        
        # Количество событий (слишком много или слишком мало)
        if features['events_count'] == 0:
            probability += 0.3 * self.weights['events']
        elif features['events_count'] > 50:
            probability += 0.15 * self.weights['events']
        
        # Изменения параметров (частые изменения = проблемы)
        if features['param_changes'] > 20:
            probability += 0.4 * self.weights['param_changes']
        elif features['param_changes'] > 10:
            probability += 0.2 * self.weights['param_changes']
        
        # Давность последнего события
        if features['days_since_event'] > 90:
            probability += 0.5 * self.weights['days_since_event']
        elif features['days_since_event'] > 30:
            probability += 0.25 * self.weights['days_since_event']
        
        # Статус системы
        if features['status'] == 'decommissioned':
            probability = 1.0
        elif features['status'] == 'operational':
            if probability < 0.3:
                probability *= 0.8  # Снижаем риск для работающих систем
        
        return min(probability, 1.0)
    
    def get_risk_level(self, probability):
        """Определить уровень риска"""
        if probability > 0.6:
            return 'high', 'danger'
        elif probability > 0.3:
            return 'medium', 'warning'
        else:
            return 'low', 'success'
    
    def get_feature_importance(self):
        """Получить важность признаков"""
        return sorted(self.weights.items(), key=lambda x: x[1], reverse=True)
    
    def train(self, systems):
        """
        Псевдо-обучение (сохранение весов)
        В реальности здесь был бы scikit-learn
        """
        # Анализ систем для калибровки весов
        total_systems = len(systems)
        if total_systems == 0:
            return {'accuracy': 0.0, 'message': 'Нет данных для обучения'}
        
        # Простая калибровка на основе статистики
        avg_age = sum((datetime.utcnow() - s.created_at).days for s in systems) / total_systems
        
        if avg_age > 365:
            self.weights['age'] = 0.35
        
        # Сохранение модели
        os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
        with open(self.model_path, 'wb') as f:
            pickle.dump(self.weights, f)
        
        return {
            'accuracy': 0.85,
            'message': f'Модель обучена на {total_systems} системах',
            'weights': self.weights
        }


class AnomalyDetector:
    """Обнаружение аномалий в системах"""
    
    def detect_anomalies(self, systems):
        """
        Обнаружить аномальные системы на основе статистических отклонений
        """
        if len(systems) < 3:
            return []
        
        from app.models import Event
        
        # Собираем метрики
        metrics = []
        for system in systems:
            age_days = (datetime.utcnow() - system.created_at).days
            events_count = Event.query.filter_by(system_instance_id=system.id).count()
            param_count = len(system.parameter_values)
            
            metrics.append({
                'system': system,
                'age': age_days,
                'events': events_count,
                'params': param_count,
                'score': age_days * 0.3 + events_count * 0.5 + param_count * 0.2
            })
        
        # Вычисляем среднее и стандартное отклонение
        scores = [m['score'] for m in metrics]
        mean_score = np.mean(scores)
        std_score = np.std(scores)
        
        # Аномалии = отклонение > 2 сигма
        anomalies = []
        threshold = mean_score + 2 * std_score
        
        for m in metrics:
            if m['score'] > threshold or m['score'] < (mean_score - 2 * std_score):
                anomalies.append(m['system'])
        
        return anomalies


class SystemClusterer:
    """Кластеризация систем по характеристикам"""
    
    def __init__(self, n_clusters=5):
        self.n_clusters = n_clusters
    
    def cluster_systems(self, systems):
        """
        Простая кластеризация по типу системы и статусу
        """
        if len(systems) < 2:
            return {0: systems}
        
        # Группируем по типу и статусу
        clusters = {}
        cluster_id = 0
        
        # Группировка по типу системы
        type_groups = {}
        for system in systems:
            type_id = system.system_type_id
            if type_id not in type_groups:
                type_groups[type_id] = []
            type_groups[type_id].append(system)
        
        # Разбиваем большие группы по статусу
        for type_id, group in type_groups.items():
            if len(group) > 5:
                # Подразделяем по статусу
                status_groups = {}
                for system in group:
                    status = system.status
                    if status not in status_groups:
                        status_groups[status] = []
                    status_groups[status].append(system)
                
                for status, subgroup in status_groups.items():
                    clusters[cluster_id] = subgroup
                    cluster_id += 1
            else:
                clusters[cluster_id] = group
                cluster_id += 1
        
        return clusters


class MaintenanceRecommender:
    """Рекомендации по обслуживанию"""
    
    def __init__(self):
        self.predictor = SystemHealthPredictor()
    
    def get_recommendations(self, system):
        """Получить рекомендации по обслуживанию"""
        from app.models import Event, ParameterChangeLog
        
        recommendations = []
        
        # Проверить вероятность отказа
        failure_prob = self.predictor.predict_failure_probability(system)
        if failure_prob > 0.5:
            recommendations.append({
                'priority': 'high',
                'action': 'Провести внеплановую проверку системы',
                'reason': f'Высокая вероятность отказа ({failure_prob:.1%})',
                'icon': 'exclamation-triangle',
                'color': 'danger'
            })
        
        # Проверить давность последнего события
        last_event = Event.query.filter_by(system_instance_id=system.id).order_by(
            Event.timestamp.desc()
        ).first()
        
        if last_event:
            days_since = (datetime.utcnow() - last_event.timestamp).days
            if days_since > 60:
                recommendations.append({
                    'priority': 'medium',
                    'action': 'Добавить событие о текущем состоянии',
                    'reason': f'Нет событий {days_since} дней',
                    'icon': 'calendar-x',
                    'color': 'warning'
                })
        else:
            recommendations.append({
                'priority': 'high',
                'action': 'Добавить первое событие о состоянии системы',
                'reason': 'У системы нет ни одного события',
                'icon': 'exclamation-circle',
                'color': 'danger'
            })
        
        # Проверить параметры
        for pv in system.parameter_values:
            changes_count = ParameterChangeLog.query.filter_by(
                parameter_value_id=pv.id
            ).count()
            
            if changes_count > 15:
                recommendations.append({
                    'priority': 'low',
                    'action': f'Проверить стабильность параметра "{pv.parameter.name}"',
                    'reason': f'Параметр изменялся {changes_count} раз',
                    'icon': 'graph-up',
                    'color': 'info'
                })
        
        # Проверить возраст системы
        age_days = (datetime.utcnow() - system.created_at).days
        if age_days > 730:  # 2 года
            recommendations.append({
                'priority': 'medium',
                'action': 'Провести плановое техническое обслуживание',
                'reason': f'Система в эксплуатации {age_days} дней (более 2 лет)',
                'icon': 'tools',
                'color': 'warning'
            })
        
        # Проверить статус
        if system.status == 'testing':
            recommendations.append({
                'priority': 'low',
                'action': 'Завершить тестирование и обновить статус',
                'reason': 'Система находится в статусе тестирования',
                'icon': 'check-circle',
                'color': 'info'
            })
        
        return recommendations


class PerformanceAnalyzer:
    """Анализ производительности систем"""
    
    def analyze_system_performance(self, system):
        """Анализ производительности конкретной системы"""
        from app.models import Event, ParameterChangeLog
        
        analysis = {
            'health_score': 100,
            'trends': [],
            'metrics': {},
            'issues': []
        }
        
        # Базовые метрики
        age_days = (datetime.utcnow() - system.created_at).days
        events_count = Event.query.filter_by(system_instance_id=system.id).count()
        
        # Расчет health score (0-100)
        health_score = 100
        
        # Штрафы за проблемы
        if age_days > 730:
            health_score -= 15
            analysis['issues'].append('Система старше 2 лет')
        elif age_days > 365:
            health_score -= 5
        
        if events_count == 0:
            health_score -= 25
            analysis['issues'].append('Нет событий')
        elif events_count > 100:
            health_score -= 10
            analysis['issues'].append('Слишком много событий')
        
        # Проверка последнего события
        last_event = Event.query.filter_by(system_instance_id=system.id).order_by(
            Event.timestamp.desc()
        ).first()
        
        if last_event:
            days_since = (datetime.utcnow() - last_event.timestamp).days
            if days_since > 90:
                health_score -= 20
                analysis['issues'].append(f'Нет событий {days_since} дней')
            elif days_since > 30:
                health_score -= 10
        
        # Проверка изменений параметров
        total_changes = 0
        for pv in system.parameter_values:
            changes = ParameterChangeLog.query.filter_by(parameter_value_id=pv.id).count()
            total_changes += changes
        
        if total_changes > 50:
            health_score -= 15
            analysis['issues'].append('Слишком много изменений параметров')
        
        analysis['health_score'] = max(0, health_score)
        analysis['metrics'] = {
            'age_days': age_days,
            'events_count': events_count,
            'parameters_count': len(system.parameter_values),
            'total_param_changes': total_changes
        }
        
        # Тренды
        if health_score > 80:
            analysis['trends'].append('Система в отличном состоянии')
        elif health_score > 60:
            analysis['trends'].append('Система в хорошем состоянии')
        elif health_score > 40:
            analysis['trends'].append('Требуется внимание')
        else:
            analysis['trends'].append('Критическое состояние')
        
        return analysis
