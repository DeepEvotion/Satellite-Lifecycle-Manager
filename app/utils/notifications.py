from flask import url_for, current_app
from app import db
from app.models import Notification, User


def create_notification(user_id, title, message, notification_type='info', link=None):
    """Создать уведомление для пользователя"""
    notification = Notification(
        user_id=user_id,
        title=title,
        message=message,
        notification_type=notification_type,
        link=link
    )
    db.session.add(notification)
    db.session.commit()
    
    current_app.logger.info(f'Notification created for user {user_id}: {title}')
    return notification


def notify_admins(title, message, notification_type='info', link=None):
    """Уведомить всех администраторов"""
    admins = User.query.filter_by(role='admin').all()
    for admin in admins:
        create_notification(admin.id, title, message, notification_type, link)


def notify_status_change(system, old_status, new_status, changed_by):
    """Уведомить о смене статуса системы"""
    notify_admins(
        title=f'Изменен статус системы {system.serial_number}',
        message=f'{changed_by.username} изменил статус с "{old_status}" на "{new_status}"',
        notification_type='info',
        link=url_for('systems.view_system', id=system.id)
    )


def notify_overdue_reminder(reminder):
    """Уведомить о просроченном напоминании"""
    create_notification(
        user_id=reminder.created_by_user_id,
        title='Просроченное напоминание',
        message=f'Напоминание "{reminder.title}" просрочено с {reminder.due_date.strftime("%d.%m.%Y")}',
        notification_type='warning',
        link=url_for('reminders.list_reminders')
    )


def notify_new_event(event):
    """Уведомить о новом событии"""
    # Уведомить администраторов и старших инженеров
    users = User.query.filter(User.role.in_(['admin', 'senior_engineer'])).all()
    for user in users:
        if user.id != event.created_by_user_id:  # Не уведомлять создателя
            create_notification(
                user_id=user.id,
                title=f'Новое событие: {event.system_instance.serial_number}',
                message=event.description[:100],
                notification_type='info',
                link=url_for('systems.view_system', id=event.system_instance_id)
            )


def notify_parameter_change(system, parameter_name, old_value, new_value, changed_by):
    """Уведомить об изменении параметра"""
    notify_admins(
        title=f'Изменен параметр системы {system.serial_number}',
        message=f'{changed_by.username} изменил {parameter_name}: {old_value} → {new_value}',
        notification_type='info',
        link=url_for('systems.view_system', id=system.id)
    )
