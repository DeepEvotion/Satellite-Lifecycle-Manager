import pytest
import json
from app import db
from app.models import User, SystemType, SystemInstance, Event


class TestAPIv1:
    """Tests for API v1 endpoints."""
    
    def test_get_systems_unauthorized(self, client):
        """Test API access without authentication."""
        response = client.get('/api/v1/systems')
        assert response.status_code == 401
    
    def test_get_systems_authorized(self, client, auth_headers):
        """Test getting systems list via API."""
        response = client.get('/api/v1/systems', headers=auth_headers)
        assert response.status_code == 200
        data = json.loads(response.data)
        assert 'systems' in data
    
    def test_create_system_via_api(self, client, auth_headers, system_type):
        """Test creating system via API."""
        system_data = {
            'system_type_id': system_type.id,
            'serial_number': 'API-TEST-001',
            'status': 'active'
        }
        response = client.post('/api/v1/systems', 
                             headers=auth_headers,
                             data=json.dumps(system_data),
                             content_type='application/json')
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['serial_number'] == 'API-TEST-001'
    
    def test_get_system_by_id(self, client, auth_headers, system_instance):
        """Test getting specific system via API."""
        response = client.get(f'/api/v1/systems/{system_instance.id}', 
                            headers=auth_headers)
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['id'] == system_instance.id
    
    def test_update_system_via_api(self, client, auth_headers, system_instance):
        """Test updating system via API."""
        update_data = {'status': 'maintenance'}
        response = client.put(f'/api/v1/systems/{system_instance.id}',
                            headers=auth_headers,
                            data=json.dumps(update_data),
                            content_type='application/json')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'maintenance'
    
    def test_create_event_via_api(self, client, auth_headers, system_instance):
        """Test creating event via API."""
        event_data = {
            'system_instance_id': system_instance.id,
            'description': 'API test event'
        }
        response = client.post('/api/v1/events',
                             headers=auth_headers,
                             data=json.dumps(event_data),
                             content_type='application/json')
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['description'] == 'API test event'
    
    def test_get_events(self, client, auth_headers):
        """Test getting events list via API."""
        response = client.get('/api/v1/events', headers=auth_headers)
        assert response.status_code == 200
        data = json.loads(response.data)
        assert 'events' in data
    
    def test_api_pagination(self, client, auth_headers):
        """Test API pagination."""
        response = client.get('/api/v1/systems?page=1&per_page=5', 
                            headers=auth_headers)
        assert response.status_code == 200
        data = json.loads(response.data)
        assert 'pagination' in data
        assert data['pagination']['page'] == 1
        assert data['pagination']['per_page'] == 5
    
    def test_api_filtering(self, client, auth_headers, system_type):
        """Test API filtering."""
        response = client.get(f'/api/v1/systems?system_type_id={system_type.id}', 
                            headers=auth_headers)
        assert response.status_code == 200
        data = json.loads(response.data)
        for system in data['systems']:
            assert system['system_type_id'] == system_type.id