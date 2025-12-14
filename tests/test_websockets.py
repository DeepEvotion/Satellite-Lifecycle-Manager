import pytest
from app import socketio, db
from app.models import User, SystemInstance, Event


class TestWebSocketEvents:
    """Tests for WebSocket functionality."""
    
    def test_connect_authenticated_user(self, app, admin_user):
        """Test WebSocket connection with authenticated user."""
        client = socketio.test_client(app, auth={'user_id': admin_user.id})
        assert client.is_connected()
        
        # Check if user_connected event was emitted
        received = client.get_received()
        assert len(received) > 0
        
        client.disconnect()
    
    def test_connect_unauthenticated_user(self, app):
        """Test WebSocket connection without authentication."""
        client = socketio.test_client(app)
        # Should still connect but with limited functionality
        assert client.is_connected()
        client.disconnect()
    
    def test_join_system_room(self, app, admin_user, system_instance):
        """Test joining system-specific room."""
        client = socketio.test_client(app, auth={'user_id': admin_user.id})
        
        # Join system room
        client.emit('join_system', {'system_id': system_instance.id})
        
        # Check if joined_system event was received
        received = client.get_received()
        join_events = [r for r in received if r['name'] == 'joined_system']
        assert len(join_events) > 0
        assert join_events[0]['args'][0]['system_id'] == system_instance.id
        
        client.disconnect()
    
    def test_leave_system_room(self, app, admin_user, system_instance):
        """Test leaving system-specific room."""
        client = socketio.test_client(app, auth={'user_id': admin_user.id})
        
        # Join then leave system room
        client.emit('join_system', {'system_id': system_instance.id})
        client.emit('leave_system', {'system_id': system_instance.id})
        
        client.disconnect()
    
    def test_create_event_via_websocket(self, app, admin_user, system_instance):
        """Test creating event via WebSocket."""
        with app.app_context():
            client = socketio.test_client(app, auth={'user_id': admin_user.id})
            
            # Join system room first
            client.emit('join_system', {'system_id': system_instance.id})
            
            # Create event
            client.emit('new_event', {
                'system_id': system_instance.id,
                'description': 'WebSocket test event'
            })
            
            # Check if event_created event was received
            received = client.get_received()
            event_created = [r for r in received if r['name'] == 'event_created']
            assert len(event_created) > 0
            assert event_created[0]['args'][0]['event']['description'] == 'WebSocket test event'
            
            # Verify event was actually created in database
            event = Event.query.filter_by(description='WebSocket test event').first()
            assert event is not None
            assert event.system_instance_id == system_instance.id
            
            client.disconnect()
    
    def test_websocket_error_handling(self, app, admin_user):
        """Test WebSocket error handling."""
        client = socketio.test_client(app, auth={'user_id': admin_user.id})
        
        # Try to create event without required fields
        client.emit('new_event', {'system_id': None, 'description': ''})
        
        # Check if error event was received
        received = client.get_received()
        error_events = [r for r in received if r['name'] == 'error']
        assert len(error_events) > 0
        
        client.disconnect()
    
    def test_online_users_tracking(self, app, admin_user, regular_user):
        """Test online users tracking."""
        client1 = socketio.test_client(app, auth={'user_id': admin_user.id})
        client2 = socketio.test_client(app, auth={'user_id': regular_user.id})
        
        # Both clients should receive online_users_update
        received1 = client1.get_received()
        received2 = client2.get_received()
        
        # Check for user_connected events
        connect_events1 = [r for r in received1 if r['name'] == 'user_connected']
        connect_events2 = [r for r in received2 if r['name'] == 'user_connected']
        
        assert len(connect_events1) > 0 or len(connect_events2) > 0
        
        client1.disconnect()
        client2.disconnect()