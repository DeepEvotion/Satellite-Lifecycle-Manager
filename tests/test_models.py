import pytest
from app import db
from app.models import User, SystemType, SystemParameter, SystemInstance, ParameterValue, Event, ParameterChangeLog


class TestUserModel:
    """Tests for User model."""
    
    def test_create_user(self, app):
        """Test user creation."""
        with app.app_context():
            user = User(username='testuser', role='admin')
            user.set_password('password123')
            db.session.add(user)
            db.session.commit()
            
            assert user.id is not None
            assert user.username == 'testuser'
            assert user.role == 'admin'
    
    def test_password_hashing(self, app):
        """Test password hashing and verification."""
        with app.app_context():
            user = User(username='hashtest', role='admin')
            user.set_password('mypassword')
            
            assert user.password_hash != 'mypassword'
            assert user.check_password('mypassword') is True
            assert user.check_password('wrongpassword') is False
    
    def test_user_roles(self, app):
        """Test user role checking."""
        with app.app_context():
            admin = User(username='admin', role='admin')
            senior = User(username='senior', role='senior_engineer')
            junior = User(username='junior', role='junior_engineer')
            
            assert admin.has_role('admin') is True
            assert admin.has_role(['admin', 'senior_engineer']) is True
            assert senior.can_manage_system_types() is True
            assert junior.can_manage_system_types() is False
            assert junior.can_add_events() is True


class TestSystemTypeModel:
    """Tests for SystemType model."""
    
    def test_create_system_type(self, app):
        """Test system type creation."""
        with app.app_context():
            st = SystemType(name='Power System', description='Main power unit')
            db.session.add(st)
            db.session.commit()
            
            assert st.id is not None
            assert st.name == 'Power System'
    
    def test_unique_name(self, app):
        """Test that system type names must be unique."""
        with app.app_context():
            st1 = SystemType(name='Unique Name')
            db.session.add(st1)
            db.session.commit()
            
            st2 = SystemType(name='Unique Name')
            db.session.add(st2)
            
            with pytest.raises(Exception):
                db.session.commit()


class TestSystemInstanceModel:
    """Tests for SystemInstance model."""
    
    def test_create_instance(self, app, init_database):
        """Test system instance creation."""
        with app.app_context():
            data = init_database
            system_type = SystemType.query.filter_by(name='Test Type').first()
            
            instance = SystemInstance(
                serial_number='SN-001',
                system_type_id=system_type.id,
                status='active'
            )
            db.session.add(instance)
            db.session.commit()
            
            assert instance.id is not None
            assert instance.serial_number == 'SN-001'
    
    def test_unique_serial_number(self, app, init_database):
        """Test that serial numbers must be unique."""
        with app.app_context():
            system_type = SystemType.query.filter_by(name='Test Type').first()
            
            inst1 = SystemInstance(serial_number='UNIQUE-SN', system_type_id=system_type.id)
            db.session.add(inst1)
            db.session.commit()
            
            inst2 = SystemInstance(serial_number='UNIQUE-SN', system_type_id=system_type.id)
            db.session.add(inst2)
            
            with pytest.raises(Exception):
                db.session.commit()


class TestEventModel:
    """Tests for Event model."""
    
    def test_create_event(self, app, init_database):
        """Test event creation."""
        with app.app_context():
            system_type = SystemType.query.filter_by(name='Test Type').first()
            user = User.query.filter_by(username='testadmin').first()
            
            instance = SystemInstance(serial_number='EVENT-TEST', system_type_id=system_type.id)
            db.session.add(instance)
            db.session.flush()
            
            event = Event(
                system_instance_id=instance.id,
                created_by_user_id=user.id,
                description='Test event'
            )
            db.session.add(event)
            db.session.commit()
            
            assert event.id is not None
            assert event.description == 'Test event'
            assert event.timestamp is not None


class TestParameterChangeLog:
    """Tests for ParameterChangeLog model."""
    
    def test_create_change_log(self, app, init_database):
        """Test parameter change log creation."""
        with app.app_context():
            system_type = SystemType.query.filter_by(name='Test Type').first()
            param = SystemParameter.query.filter_by(name='Test Param').first()
            user = User.query.filter_by(username='testadmin').first()
            
            instance = SystemInstance(serial_number='LOG-TEST', system_type_id=system_type.id)
            db.session.add(instance)
            db.session.flush()
            
            pv = ParameterValue(
                system_instance_id=instance.id,
                system_parameter_id=param.id,
                value='initial'
            )
            db.session.add(pv)
            db.session.flush()
            
            log = ParameterChangeLog(
                parameter_value_id=pv.id,
                changed_by_user_id=user.id,
                old_value='initial',
                new_value='updated'
            )
            db.session.add(log)
            db.session.commit()
            
            assert log.id is not None
            assert log.old_value == 'initial'
            assert log.new_value == 'updated'
