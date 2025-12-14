from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db, login_manager


class User(db.Model, UserMixin):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    language = db.Column(db.String(5), default='ru')  # Предпочитаемый язык
    timezone = db.Column(db.String(50), default='UTC')  # Временная зона
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def has_role(self, roles):
        if isinstance(roles, str):
            roles = [roles]
        return self.role in roles
    
    def can_manage_system_types(self):
        return self.role in ['admin', 'senior_engineer']
    
    def can_manage_systems(self):
        return self.role in ['admin', 'senior_engineer']
    
    def can_add_events(self):
        return self.role in ['admin', 'senior_engineer', 'junior_engineer']


    def can_access_system(self, system, required_level='read'):
        """Проверить доступ к конкретной системе"""
        if self.role == 'admin':
            return True
        
        # Проверить прямой доступ пользователя
        user_access = SystemAccess.query.filter_by(
            user_id=self.id,
            system_instance_id=system.id
        ).first()
        
        if user_access and not user_access.is_expired():
            if self._check_access_level(user_access.access_level, required_level):
                return True
        
        # Проверить доступ через группы
        user_groups = UserGroupMember.query.filter_by(user_id=self.id).all()
        for membership in user_groups:
            group_access = SystemAccess.query.filter_by(
                group_id=membership.group_id,
                system_instance_id=system.id
            ).first()
            
            if group_access and not group_access.is_expired():
                if self._check_access_level(group_access.access_level, required_level):
                    return True
        
        return False
    
    def _check_access_level(self, granted_level, required_level):
        """Проверить уровень доступа"""
        levels = {'read': 1, 'write': 2, 'admin': 3}
        return levels.get(granted_level, 0) >= levels.get(required_level, 0)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


class SystemType(db.Model):
    __tablename__ = 'system_types'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    parameters = db.relationship('SystemParameter', backref='system_type', cascade='all, delete-orphan', lazy='dynamic')
    instances = db.relationship('SystemInstance', backref='system_type', lazy='dynamic')


class SystemParameter(db.Model):
    __tablename__ = 'system_parameters'
    
    id = db.Column(db.Integer, primary_key=True)
    system_type_id = db.Column(db.Integer, db.ForeignKey('system_types.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    data_type = db.Column(db.String(50), default='string')


class SystemInstance(db.Model):
    __tablename__ = 'system_instances'
    
    id = db.Column(db.Integer, primary_key=True)
    system_type_id = db.Column(db.Integer, db.ForeignKey('system_types.id'), nullable=False)
    serial_number = db.Column(db.String(100), unique=True, nullable=False)
    status = db.Column(db.String(50), default='active')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    parameter_values = db.relationship('ParameterValue', backref='system_instance', cascade='all, delete-orphan', lazy='dynamic')
    events = db.relationship('Event', backref='system_instance', order_by='Event.timestamp.desc()', lazy='dynamic')
    
    def change_status(self, new_status, user_id, comment=''):
        """Изменить статус системы с валидацией и логированием"""
        if not SystemStatus.can_transition(self.status, new_status):
            raise ValueError(f'Невозможно изменить статус с "{self.status}" на "{new_status}"')
        
        old_status = self.status
        self.status = new_status
        
        # Создать запись в истории
        log = StatusChangeLog(
            system_instance_id=self.id,
            old_status=old_status,
            new_status=new_status,
            changed_by_user_id=user_id,
            comment=comment
        )
        db.session.add(log)
        
        return log


class ParameterValue(db.Model):
    __tablename__ = 'parameter_values'
    
    id = db.Column(db.Integer, primary_key=True)
    system_instance_id = db.Column(db.Integer, db.ForeignKey('system_instances.id'), nullable=False)
    system_parameter_id = db.Column(db.Integer, db.ForeignKey('system_parameters.id'), nullable=False)
    value = db.Column(db.Text)
    
    parameter = db.relationship('SystemParameter')
    change_logs = db.relationship('ParameterChangeLog', backref='parameter_value', order_by='ParameterChangeLog.changed_at.desc()', lazy='dynamic')


class Event(db.Model):
    __tablename__ = 'events'
    
    id = db.Column(db.Integer, primary_key=True)
    system_instance_id = db.Column(db.Integer, db.ForeignKey('system_instances.id'), nullable=False)
    created_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    description = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    created_by = db.relationship('User')


class ParameterChangeLog(db.Model):
    __tablename__ = 'parameter_change_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    parameter_value_id = db.Column(db.Integer, db.ForeignKey('parameter_values.id'), nullable=False)
    changed_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    old_value = db.Column(db.Text)
    new_value = db.Column(db.Text)
    changed_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    changed_by = db.relationship('User')


class Attachment(db.Model):
    __tablename__ = 'attachments'
    
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    file_type = db.Column(db.String(100))
    file_size = db.Column(db.Integer)
    system_instance_id = db.Column(db.Integer, db.ForeignKey('system_instances.id'), nullable=True)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=True)
    uploaded_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    description = db.Column(db.Text)
    
    uploaded_by = db.relationship('User')
    system_instance = db.relationship('SystemInstance', backref='attachments')
    event = db.relationship('Event', backref='attachments')


class Reminder(db.Model):
    __tablename__ = 'reminders'
    
    id = db.Column(db.Integer, primary_key=True)
    system_instance_id = db.Column(db.Integer, db.ForeignKey('system_instances.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    due_date = db.Column(db.DateTime, nullable=False)
    reminder_type = db.Column(db.String(50), default='check')
    is_completed = db.Column(db.Boolean, default=False)
    completed_at = db.Column(db.DateTime)
    completed_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    system_instance = db.relationship('SystemInstance', backref='reminders')
    created_by = db.relationship('User', foreign_keys=[created_by_user_id])
    completed_by = db.relationship('User', foreign_keys=[completed_by_user_id])


class StatusChangeLog(db.Model):
    """История изменения статусов систем"""
    __tablename__ = 'status_change_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    system_instance_id = db.Column(db.Integer, db.ForeignKey('system_instances.id'), nullable=False)
    old_status = db.Column(db.String(50))
    new_status = db.Column(db.String(50), nullable=False)
    changed_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    comment = db.Column(db.Text)
    changed_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    system_instance = db.relationship('SystemInstance', backref='status_history')
    changed_by = db.relationship('User')


# Константы статусов и переходов
class SystemStatus:
    DESIGN = 'design'
    PRODUCTION = 'production'
    TESTING = 'testing'
    READY = 'ready'
    OPERATIONAL = 'operational'
    DECOMMISSIONED = 'decommissioned'
    
    CHOICES = [
        (DESIGN, 'Проектирование'),
        (PRODUCTION, 'Производство'),
        (TESTING, 'Тестирование'),
        (READY, 'Готова к эксплуатации'),
        (OPERATIONAL, 'В эксплуатации'),
        (DECOMMISSIONED, 'Списана')
    ]
    
    # Разрешенные переходы между статусами
    TRANSITIONS = {
        DESIGN: [PRODUCTION],
        PRODUCTION: [TESTING, DESIGN],
        TESTING: [READY, PRODUCTION],
        READY: [OPERATIONAL, TESTING],
        OPERATIONAL: [DECOMMISSIONED],
        DECOMMISSIONED: []
    }
    
    @classmethod
    def can_transition(cls, from_status, to_status):
        """Проверить возможность перехода между статусами"""
        return to_status in cls.TRANSITIONS.get(from_status, [])
    
    @classmethod
    def get_available_transitions(cls, current_status):
        """Получить доступные переходы из текущего статуса"""
        return cls.TRANSITIONS.get(current_status, [])


class SystemSnapshot(db.Model):
    """Снимки систем для версионирования"""
    __tablename__ = 'system_snapshots'
    
    id = db.Column(db.Integer, primary_key=True)
    system_instance_id = db.Column(db.Integer, db.ForeignKey('system_instances.id'), nullable=False)
    snapshot_data = db.Column(db.Text, nullable=False)  # JSON с параметрами
    created_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    comment = db.Column(db.Text)
    
    system = db.relationship('SystemInstance', backref='snapshots')
    created_by = db.relationship('User')


class SystemAccess(db.Model):
    """Права доступа пользователей/групп к системам"""
    __tablename__ = 'system_access'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    group_id = db.Column(db.Integer, db.ForeignKey('user_groups.id'), nullable=True)
    system_instance_id = db.Column(db.Integer, db.ForeignKey('system_instances.id'), nullable=False)
    access_level = db.Column(db.String(20), default='read')  # read, write, admin
    granted_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    granted_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=True)
    
    user = db.relationship('User', foreign_keys=[user_id], backref='system_accesses')
    group = db.relationship('UserGroup', backref='system_accesses')
    system = db.relationship('SystemInstance', backref='user_accesses')
    granted_by = db.relationship('User', foreign_keys=[granted_by_user_id])
    
    def is_expired(self):
        """Проверить, истек ли срок доступа"""
        if self.expires_at is None:
            return False
        return datetime.utcnow() > self.expires_at


def init_default_users():
    if User.query.count() == 0:
        users_data = [
            ('admin', 'admin123', 'admin'),
            ('senior', 'senior123', 'senior_engineer'),
            ('junior', 'junior123', 'junior_engineer'),
        ]
        for username, password, role in users_data:
            user = User(username=username, role=role)
            user.set_password(password)
            db.session.add(user)
        db.session.commit()


class Notification(db.Model):
    """Уведомления пользователей"""
    __tablename__ = 'notifications'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text)
    notification_type = db.Column(db.String(50))  # info, warning, error, success
    is_read = db.Column(db.Boolean, default=False)
    link = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user = db.relationship('User', backref='notifications')


class Comment(db.Model):
    """Комментарии к системам и событиям"""
    __tablename__ = 'comments'
    
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    system_instance_id = db.Column(db.Integer, db.ForeignKey('system_instances.id'), nullable=True)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=True)
    parent_comment_id = db.Column(db.Integer, db.ForeignKey('comments.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, onupdate=datetime.utcnow)
    is_edited = db.Column(db.Boolean, default=False)
    
    author = db.relationship('User')
    system_instance = db.relationship('SystemInstance', backref='comments')
    event = db.relationship('Event', backref='comments')
    replies = db.relationship('Comment', backref=db.backref('parent', remote_side=[id]))
    
    def can_edit(self, user):
        """Можно редактировать свой комментарий в течение 5 минут"""
        if self.author_id != user.id:
            return False
        time_diff = datetime.utcnow() - self.created_at
        return time_diff.total_seconds() < 300


class AuditLog(db.Model):
    """Журнал аудита всех действий"""
    __tablename__ = 'audit_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    action = db.Column(db.String(100), nullable=False)
    resource_type = db.Column(db.String(50))
    resource_id = db.Column(db.Integer)
    details = db.Column(db.Text)
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.String(500))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    success = db.Column(db.Boolean, default=True)
    
    user = db.relationship('User')
    
    def get_parameters(self):
        import json
        return json.loads(self.parameters_json) if self.parameters_json else {}


class WikiPage(db.Model):
    """Страницы Wiki документации"""
    __tablename__ = 'wiki_pages'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    slug = db.Column(db.String(200), unique=True, nullable=False)
    content = db.Column(db.Text)
    category = db.Column(db.String(100))
    created_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, onupdate=datetime.utcnow)
    is_public = db.Column(db.Boolean, default=True)
    views_count = db.Column(db.Integer, default=0)
    
    created_by = db.relationship('User')
    revisions = db.relationship('WikiRevision', backref='page', order_by='WikiRevision.created_at.desc()')
    
    def to_html(self):
        """Конвертировать Markdown в HTML"""
        try:
            import markdown
            return markdown.markdown(self.content, extensions=['fenced_code', 'tables', 'toc'])
        except:
            return self.content


class WikiRevision(db.Model):
    """История изменений Wiki страниц"""
    __tablename__ = 'wiki_revisions'
    
    id = db.Column(db.Integer, primary_key=True)
    page_id = db.Column(db.Integer, db.ForeignKey('wiki_pages.id'))
    content = db.Column(db.Text)
    comment = db.Column(db.String(500))
    created_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    created_by = db.relationship('User')


# ============================================
# ПРАВА ДОСТУПА НА УРОВНЕ ДАННЫХ
# ============================================

class UserGroup(db.Model):
    """Группы пользователей для управления доступом"""
    __tablename__ = 'user_groups'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    created_by = db.relationship('User', foreign_keys=[created_by_user_id])
    members = db.relationship('UserGroupMember', backref='group', cascade='all, delete-orphan')


class UserGroupMember(db.Model):
    """Члены групп пользователей"""
    __tablename__ = 'user_group_members'
    
    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey('user_groups.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    added_at = db.Column(db.DateTime, default=datetime.utcnow)
    added_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    user = db.relationship('User', foreign_keys=[user_id])
    added_by = db.relationship('User', foreign_keys=[added_by_user_id])
    
    __table_args__ = (db.UniqueConstraint('group_id', 'user_id', name='unique_group_member'),)


class SystemTemplate(db.Model):
    """Шаблоны систем для быстрого создания"""
    __tablename__ = 'system_templates'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    system_type_id = db.Column(db.Integer, db.ForeignKey('system_types.id'), nullable=False)
    default_parameters_json = db.Column(db.Text)
    is_public = db.Column(db.Boolean, default=True)
    created_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    usage_count = db.Column(db.Integer, default=0)
    
    system_type = db.relationship('SystemType')
    created_by = db.relationship('User')
    
    def get_default_parameters(self):
        import json
        return json.loads(self.default_parameters_json) if self.default_parameters_json else {}


class SystemTag(db.Model):
    """Теги для систем"""
    __tablename__ = 'system_tags'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    color = db.Column(db.String(7), default='#6c757d')  # HEX цвет
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class SystemInstanceTag(db.Model):
    """Связь систем с тегами"""
    __tablename__ = 'system_instance_tags'
    
    id = db.Column(db.Integer, primary_key=True)
    system_instance_id = db.Column(db.Integer, db.ForeignKey('system_instances.id'), nullable=False)
    tag_id = db.Column(db.Integer, db.ForeignKey('system_tags.id'), nullable=False)
    added_at = db.Column(db.DateTime, default=datetime.utcnow)
    added_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    system_instance = db.relationship('SystemInstance')
    tag = db.relationship('SystemTag')
    added_by = db.relationship('User')
    
    __table_args__ = (db.UniqueConstraint('system_instance_id', 'tag_id', name='unique_system_tag'),)


class UserFavorite(db.Model):
    """Избранные системы пользователей"""
    __tablename__ = 'user_favorites'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    system_instance_id = db.Column(db.Integer, db.ForeignKey('system_instances.id'), nullable=False)
    added_at = db.Column(db.DateTime, default=datetime.utcnow)
    notes = db.Column(db.Text)
    
    user = db.relationship('User')
    system_instance = db.relationship('SystemInstance')
    
    __table_args__ = (db.UniqueConstraint('user_id', 'system_instance_id', name='unique_favorite'),)


class ViewHistory(db.Model):
    """История просмотров систем"""
    __tablename__ = 'view_history'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    system_instance_id = db.Column(db.Integer, db.ForeignKey('system_instances.id'), nullable=False)
    viewed_at = db.Column(db.DateTime, default=datetime.utcnow)
    duration_seconds = db.Column(db.Integer)  # Время просмотра
    
    user = db.relationship('User')
    system_instance = db.relationship('SystemInstance')


class WorkflowRule(db.Model):
    """Правила автоматизации workflow"""
    __tablename__ = 'workflow_rules'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    trigger_type = db.Column(db.String(50), nullable=False)  # status_change, parameter_change, event_created
    trigger_condition_json = db.Column(db.Text)  # JSON с условиями
    action_type = db.Column(db.String(50), nullable=False)  # send_notification, create_event, change_status
    action_params_json = db.Column(db.Text)  # JSON с параметрами действия
    is_active = db.Column(db.Boolean, default=True)
    priority = db.Column(db.Integer, default=0)
    created_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_executed_at = db.Column(db.DateTime)
    execution_count = db.Column(db.Integer, default=0)
    
    created_by = db.relationship('User')
    
    def get_trigger_condition(self):
        import json
        return json.loads(self.trigger_condition_json) if self.trigger_condition_json else {}
    
    def get_action_params(self):
        import json
        return json.loads(self.action_params_json) if self.action_params_json else {}
