import pytest
import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, db
from app.models import User, SystemType, SystemParameter, SystemInstance, ParameterValue, Event


@pytest.fixture
def app():
    """Create application for testing."""
    # Create a temporary config for testing
    test_config = {
        'database': {'type': 'sqlite', 'sqlite': {'path': ':memory:'}},
        'server': {'host': '127.0.0.1', 'port': 5000, 'debug': False},
        'secret_key': 'test-secret-key'
    }
    
    # Write temporary config
    import json
    config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'config.json')
    original_config = None
    
    if os.path.exists(config_path):
        with open(config_path, 'r') as f:
            original_config = f.read()
    
    with open(config_path, 'w') as f:
        json.dump(test_config, f)
    
    app = create_app()
    app.config['TESTING'] = True
    app.config['WTF_CSRF_ENABLED'] = False
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()
    
    # Restore original config
    if original_config:
        with open(config_path, 'w') as f:
            f.write(original_config)


@pytest.fixture
def client(app):
    """Create test client."""
    return app.test_client()


@pytest.fixture
def runner(app):
    """Create test CLI runner."""
    return app.test_cli_runner()


@pytest.fixture
def init_database(app):
    """Initialize database with test data."""
    with app.app_context():
        # Create users
        admin = User(username='testadmin', role='admin')
        admin.set_password('admin123')
        
        senior = User(username='testsenior', role='senior_engineer')
        senior.set_password('senior123')
        
        junior = User(username='testjunior', role='junior_engineer')
        junior.set_password('junior123')
        
        db.session.add_all([admin, senior, junior])
        
        # Create system type
        system_type = SystemType(name='Test Type', description='Test Description')
        db.session.add(system_type)
        db.session.flush()
        
        # Create parameter
        param = SystemParameter(system_type_id=system_type.id, name='Test Param', data_type='string')
        db.session.add(param)
        
        db.session.commit()
        
        yield {
            'admin': admin,
            'senior': senior,
            'junior': junior,
            'system_type': system_type,
            'param': param
        }

@pytest.fixture
def admin_user(app):
    """Create admin user for testing."""
    with app.app_context():
        user = User(username='admin', role='admin')
        user.set_password('password')
        db.session.add(user)
        db.session.commit()
        return user


@pytest.fixture
def regular_user(app):
    """Create regular user for testing."""
    with app.app_context():
        user = User(username='user', role='user')
        user.set_password('password')
        db.session.add(user)
        db.session.commit()
        return user


@pytest.fixture
def auth_headers(admin_user):
    """Create authentication headers for API testing."""
    import base64
    credentials = base64.b64encode(b'admin:password').decode('utf-8')
    return {
        'Authorization': f'Basic {credentials}',
        'Content-Type': 'application/json'
    }


@pytest.fixture
def system_type(app):
    """Create system type for testing."""
    with app.app_context():
        system_type = SystemType(name='Test System', description='Test system type')
        db.session.add(system_type)
        db.session.commit()
        return system_type


@pytest.fixture
def system_instance(app, system_type):
    """Create system instance for testing."""
    with app.app_context():
        system = SystemInstance(
            system_type_id=system_type.id,
            serial_number='TEST-001',
            status='active'
        )
        db.session.add(system)
        db.session.commit()
        return system