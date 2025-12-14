import pytest
from flask_login import login_user
from app import db
from app.models import User, SystemType, SystemParameter, SystemInstance


class TestAuthRoutes:
    """Tests for authentication routes."""
    
    def test_login_page(self, client):
        """Test login page loads."""
        response = client.get('/login')
        assert response.status_code == 200
        assert 'Вход в систему'.encode('utf-8') in response.data
    
    def test_login_success(self, client, init_database):
        """Test successful login."""
        response = client.post('/login', data={
            'username': 'testadmin',
            'password': 'admin123'
        }, follow_redirects=True)
        assert response.status_code == 200
    
    def test_login_failure(self, client, init_database):
        """Test failed login."""
        response = client.post('/login', data={
            'username': 'testadmin',
            'password': 'wrongpassword'
        })
        assert 'Неверное имя пользователя'.encode('utf-8') in response.data
    
    def test_logout(self, client, init_database):
        """Test logout."""
        # Login first
        client.post('/login', data={
            'username': 'testadmin',
            'password': 'admin123'
        })
        
        response = client.get('/logout', follow_redirects=True)
        assert response.status_code == 200


class TestSystemTypesRoutes:
    """Tests for system types routes."""
    
    def test_list_requires_login(self, client):
        """Test that list page requires login."""
        response = client.get('/system-types/')
        assert response.status_code == 302  # Redirect to login
    
    def test_list_system_types(self, client, init_database):
        """Test listing system types."""
        client.post('/login', data={'username': 'testadmin', 'password': 'admin123'})
        response = client.get('/system-types/')
        assert response.status_code == 200
    
    def test_create_system_type_as_admin(self, client, init_database):
        """Test creating system type as admin."""
        client.post('/login', data={'username': 'testadmin', 'password': 'admin123'})
        
        response = client.post('/system-types/new', data={
            'name': 'New System Type',
            'description': 'Test description',
            'param_name[]': ['Param1', 'Param2'],
            'param_type[]': ['string', 'number']
        }, follow_redirects=True)
        
        assert response.status_code == 200
    
    def test_create_system_type_as_junior_forbidden(self, client, init_database):
        """Test that junior engineer cannot create system types."""
        client.post('/login', data={'username': 'testjunior', 'password': 'junior123'})
        
        response = client.post('/system-types/new', data={
            'name': 'Forbidden Type',
            'description': 'Should not be created'
        })
        
        assert response.status_code == 403


class TestSystemsRoutes:
    """Tests for systems routes."""
    
    def test_list_systems(self, client, init_database):
        """Test listing systems."""
        client.post('/login', data={'username': 'testadmin', 'password': 'admin123'})
        response = client.get('/systems/')
        assert response.status_code == 200
    
    def test_search_systems(self, client, init_database):
        """Test searching systems."""
        client.post('/login', data={'username': 'testadmin', 'password': 'admin123'})
        response = client.get('/systems/?q=test')
        assert response.status_code == 200
    
    def test_create_system_as_senior(self, client, app, init_database):
        """Test creating system as senior engineer."""
        client.post('/login', data={'username': 'testsenior', 'password': 'senior123'})
        
        with app.app_context():
            system_type = SystemType.query.filter_by(name='Test Type').first()
            
            response = client.post('/systems/new', data={
                'serial_number': 'SN-NEW-001',
                'system_type_id': system_type.id
            }, follow_redirects=True)
            
            assert response.status_code == 200


class TestEventsRoutes:
    """Tests for events routes."""
    
    def test_add_event_as_junior(self, client, app, init_database):
        """Test that junior engineer can add events."""
        client.post('/login', data={'username': 'testsenior', 'password': 'senior123'})
        
        with app.app_context():
            system_type = SystemType.query.filter_by(name='Test Type').first()
            
            # Create a system first
            instance = SystemInstance(serial_number='EVENT-SN', system_type_id=system_type.id)
            db.session.add(instance)
            db.session.commit()
            instance_id = instance.id
        
        # Login as junior
        client.get('/logout')
        client.post('/login', data={'username': 'testjunior', 'password': 'junior123'})
        
        response = client.post(f'/systems/{instance_id}/events', data={
            'description': 'Test event from junior'
        }, follow_redirects=True)
        
        assert response.status_code == 200


class TestAccessControl:
    """Tests for role-based access control."""
    
    def test_admin_full_access(self, client, init_database):
        """Test admin has full access."""
        client.post('/login', data={'username': 'testadmin', 'password': 'admin123'})
        
        # Can access all pages
        assert client.get('/').status_code == 200
        assert client.get('/system-types/').status_code == 200
        assert client.get('/systems/').status_code == 200
        assert client.get('/system-types/new').status_code == 200
        assert client.get('/systems/new').status_code == 200
    
    def test_junior_limited_access(self, client, init_database):
        """Test junior engineer has limited access."""
        client.post('/login', data={'username': 'testjunior', 'password': 'junior123'})
        
        # Can view
        assert client.get('/').status_code == 200
        assert client.get('/system-types/').status_code == 200
        assert client.get('/systems/').status_code == 200
        
        # Cannot create
        assert client.get('/system-types/new').status_code == 403
        assert client.get('/systems/new').status_code == 403
