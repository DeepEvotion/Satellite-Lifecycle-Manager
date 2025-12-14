"""
Утилиты для отправки email уведомлений
"""
from flask_mail import Message
from app import mail
from flask import render_template_string


def send_email(to, subject, body, html=None):
    """Отправить email"""
    try:
        msg = Message(
            subject=subject,
            recipients=[to] if isinstance(to, str) else to,
            body=body,
            html=html
        )
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Error sending email: {e}")
        return False


def send_system_status_changed_email(user, system, old_status, new_status):
    """Email при смене статуса системы"""
    subject = f'Изменен статус системы {system.serial_number}'
    body = f"""
Здравствуйте, {user.username}!

Статус системы {system.serial_number} был изменен:
- Старый статус: {old_status}
- Новый статус: {new_status}

Тип системы: {system.system_type.name}

Для просмотра деталей перейдите по ссылке:
http://127.0.0.1:5000/systems/{system.id}

С уважением,
Satellite Lifecycle System
    """
    
    return send_email(user.email, subject, body)


def send_system_deleted_email(user, system):
    """Email при удалении системы"""
    subject = f'Система {system.serial_number} перемещена в архив'
    body = f"""
Здравствуйте, {user.username}!

Система {system.serial_number} была перемещена в архив.

Тип системы: {system.system_type.name}

Вы можете восстановить систему из архива.

С уважением,
Satellite Lifecycle System
    """
    
    return send_email(user.email, subject, body)


def send_high_risk_alert_email(user, system, probability):
    """Email при высоком риске отказа"""
    subject = f'⚠️ Высокий риск отказа: {system.serial_number}'
    body = f"""
Здравствуйте, {user.username}!

ВНИМАНИЕ! Система {system.serial_number} имеет высокий риск отказа.

Вероятность отказа: {probability:.1%}
Тип системы: {system.system_type.name}
Текущий статус: {system.status}

Рекомендуется провести внеплановую проверку системы.

Для просмотра деталей и рекомендаций:
http://127.0.0.1:5000/systems/{system.id}

С уважением,
Satellite Lifecycle System
    """
    
    return send_email(user.email, subject, body)


def send_reminder_email(user, reminder):
    """Email напоминание"""
    subject = f'Напоминание: {reminder.title}'
    body = f"""
Здравствуйте, {user.username}!

Напоминание о задаче:

Заголовок: {reminder.title}
Описание: {reminder.description}
Срок выполнения: {reminder.due_date.strftime('%d.%m.%Y %H:%M')}

Система: {reminder.system_instance.serial_number}

Для просмотра деталей:
http://127.0.0.1:5000/reminders

С уважением,
Satellite Lifecycle System
    """
    
    return send_email(user.email, subject, body)


def send_welcome_email(user):
    """Приветственное email"""
    subject = 'Добро пожаловать в Satellite Lifecycle System'
    body = f"""
Здравствуйте, {user.username}!

Добро пожаловать в систему управления жизненным циклом бортовых систем спутников!

Ваша роль: {user.role}

Вы можете войти в систему по адресу:
http://127.0.0.1:5000/login

С уважением,
Satellite Lifecycle System
    """
    
    return send_email(user.email, subject, body)
