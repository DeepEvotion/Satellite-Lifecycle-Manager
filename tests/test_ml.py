import pytest
import numpy as np
from datetime import datetime, timedelta
from app.ml.predictor import SystemPredictor
from app.ml.analyzer import SystemAnalyzer
from app.models import SystemInstance, Event, ParameterValue


class TestMLPredictor:
    """Tests for ML prediction functionality."""
    
    def test_predictor_initialization(self):
        """Test ML predictor initialization."""
        predictor = SystemPredictor()
        assert predictor is not None
        assert hasattr(predictor, 'model')
    
    def test_predict_failure_risk(self, app, system_instance):
        """Test failure risk prediction."""
        with app.app_context():
            predictor = SystemPredictor()
            
            # Create some test events for the system
            events = [
                Event(system_instance_id=system_instance.id, 
                     description='Normal operation',
                     timestamp=datetime.utcnow() - timedelta(days=5)),
                Event(system_instance_id=system_instance.id, 
                     description='Minor issue detected',
                     timestamp=datetime.utcnow() - timedelta(days=3)),
                Event(system_instance_id=system_instance.id, 
                     description='System check completed',
                     timestamp=datetime.utcnow() - timedelta(days=1))
            ]
            
            risk_score = predictor.predict_failure_risk(system_instance.id, events)
            
            assert isinstance(risk_score, (int, float))
            assert 0 <= risk_score <= 100
    
    def test_predict_maintenance_date(self, app, system_instance):
        """Test maintenance date prediction."""
        with app.app_context():
            predictor = SystemPredictor()
            
            maintenance_date = predictor.predict_maintenance_date(system_instance.id)
            
            assert isinstance(maintenance_date, datetime)
            assert maintenance_date > datetime.utcnow()
    
    def test_feature_extraction(self, app, system_instance):
        """Test feature extraction from system data."""
        with app.app_context():
            predictor = SystemPredictor()
            
            features = predictor._extract_features(system_instance.id)
            
            assert isinstance(features, (list, np.ndarray))
            assert len(features) > 0


class TestMLAnalyzer:
    """Tests for ML analysis functionality."""
    
    def test_analyzer_initialization(self):
        """Test ML analyzer initialization."""
        analyzer = SystemAnalyzer()
        assert analyzer is not None
    
    def test_analyze_system_health(self, app, system_instance):
        """Test system health analysis."""
        with app.app_context():
            analyzer = SystemAnalyzer()
            
            health_score = analyzer.analyze_system_health(system_instance.id)
            
            assert isinstance(health_score, (int, float))
            assert 0 <= health_score <= 100
    
    def test_detect_anomalies(self, app, system_instance):
        """Test anomaly detection."""
        with app.app_context():
            analyzer = SystemAnalyzer()
            
            # Create some test parameter values
            test_values = [10, 12, 11, 13, 50, 12, 11]  # 50 is an anomaly
            
            anomalies = analyzer.detect_anomalies(test_values)
            
            assert isinstance(anomalies, list)
            # Should detect the value 50 as an anomaly
            assert len(anomalies) > 0
    
    def test_trend_analysis(self, app, system_instance):
        """Test trend analysis."""
        with app.app_context():
            analyzer = SystemAnalyzer()
            
            # Create trending data
            timestamps = [datetime.utcnow() - timedelta(days=i) for i in range(10, 0, -1)]
            values = list(range(10))  # Increasing trend
            
            trend = analyzer.analyze_trend(timestamps, values)
            
            assert isinstance(trend, dict)
            assert 'direction' in trend
            assert 'slope' in trend
            assert trend['direction'] in ['increasing', 'decreasing', 'stable']
    
    def test_correlation_analysis(self, app):
        """Test parameter correlation analysis."""
        with app.app_context():
            analyzer = SystemAnalyzer()
            
            # Test data: two correlated parameters
            param1_values = [1, 2, 3, 4, 5]
            param2_values = [2, 4, 6, 8, 10]  # Perfectly correlated
            
            correlation = analyzer.calculate_correlation(param1_values, param2_values)
            
            assert isinstance(correlation, float)
            assert -1 <= correlation <= 1
            assert correlation > 0.9  # Should be highly correlated
    
    def test_performance_metrics(self, app, system_instance):
        """Test performance metrics calculation."""
        with app.app_context():
            analyzer = SystemAnalyzer()
            
            metrics = analyzer.calculate_performance_metrics(system_instance.id)
            
            assert isinstance(metrics, dict)
            assert 'uptime' in metrics
            assert 'efficiency' in metrics
            assert 'reliability' in metrics