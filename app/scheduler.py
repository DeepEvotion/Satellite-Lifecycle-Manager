"""
Планировщик автоматических задач
"""
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime, timedelta
from app import db
from app.models import Reminder, User, SystemInstance
from app.utils.notifications import create_notification
from app.utils.email import send_reminder_email, send_high_risk_alert_email


scheduler = BackgroundScheduler()


def check_overdue_reminders(app):
    """Проверка просроченных напоминаний (каждый час)"""
    print(f"[{datetime.now()}] Checking overdue reminders...")
    
    with app.app_context():
        # Найти просроченные напоминания
        overdue = Reminder.query.filter(
            Reminder.is_completed == False,
            Reminder.due_date < datetime.utcnow()
        ).all()
        
        for reminder in overdue:
            # Создать уведомление
            create_notification(
                user_id=reminder.created_by_user_id,
                title='⚠️ Просроченное напоминание',
                message=f'{reminder.title} - срок: {reminder.due_date.strftime("%d.%m.%Y")}',
                notification_type='warning',
                link=f'/reminders'
            )
            
            # Отправить email
            user = User.query.get(reminder.created_by_user_id)
            if user and user.email:
                send_reminder_email(user, reminder)
        
        print(f"Found {len(overdue)} overdue reminders")


def check_high_risk_systems(app):
    """Проверка систем с высоким риском (каждые 6 часов)"""
    print(f"[{datetime.now()}] Checking high risk systems...")
    
    from app.ml.predictive import SystemHealthPredictor
    
    with app.app_context():
        predictor = SystemHealthPredictor()
        systems = SystemInstance.query.filter_by(is_deleted=False).all()
        
        high_risk_count = 0
        for system in systems:
            prob = predictor.predict_failure_probability(system)
            
            if prob > 0.7:  # Очень высокий риск
                high_risk_count += 1
                
                # Уведомить всех администраторов
                admins = User.query.filter_by(role='admin').all()
                for admin in admins:
                    create_notification(
                        user_id=admin.id,
                        title=f'🔴 Критический риск: {system.serial_number}',
                        message=f'Вероятность отказа: {prob:.1%}',
                        notification_type='error',
                        link=f'/systems/{system.id}'
                    )
                    
                    if admin.email:
                        send_high_risk_alert_email(admin, system, prob)
        
        print(f"Found {high_risk_count} high risk systems")


def generate_daily_report(app):
    """Генерация ежедневного отчета (каждый день в 9:00)"""
    print(f"[{datetime.now()}] Generating daily report...")
    
    with app.app_context():
        # Статистика за последние 24 часа
        yesterday = datetime.utcnow() - timedelta(days=1)
        
        from app.models import Event, SystemInstance
        
        new_systems = SystemInstance.query.filter(
            SystemInstance.created_at >= yesterday
        ).count()
        
        new_events = Event.query.filter(
            Event.timestamp >= yesterday
        ).count()
        
        # Уведомить администраторов
        admins = User.query.filter_by(role='admin').all()
        for admin in admins:
            create_notification(
                user_id=admin.id,
                title='📊 Ежедневный отчет',
                message=f'За последние 24 часа: {new_systems} новых систем, {new_events} событий',
                notification_type='info',
                link='/reports/dashboard'
            )
        
        print(f"Daily report: {new_systems} systems, {new_events} events")


def cleanup_old_notifications(app):
    """Очистка старых уведомлений (каждую неделю)"""
    print(f"[{datetime.now()}] Cleaning up old notifications...")
    
    from app.models import Notification
    
    with app.app_context():
        # Удалить прочитанные уведомления старше 30 дней
        month_ago = datetime.utcnow() - timedelta(days=30)
        
        deleted = Notification.query.filter(
            Notification.is_read == True,
            Notification.created_at < month_ago
        ).delete()
        
        db.session.commit()
        print(f"Deleted {deleted} old notifications")


def start_scheduler(app):
    """Запустить планировщик"""
    if not scheduler.running:
        # Проверка просроченных напоминаний каждый час
        scheduler.add_job(
            check_overdue_reminders,
            'interval',
            hours=1,
            args=[app],
            id='check_reminders'
        )
        
        # Проверка систем с высоким риском каждые 6 часов
        scheduler.add_job(
            check_high_risk_systems,
            'interval',
            hours=6,
            args=[app],
            id='check_high_risk'
        )
        
        # Ежедневный отчет в 9:00
        scheduler.add_job(
            generate_daily_report,
            'cron',
            hour=9,
            minute=0,
            args=[app],
            id='daily_report'
        )
        
        # Очистка старых уведомлений каждую неделю в воскресенье в 3:00
        scheduler.add_job(
            cleanup_old_notifications,
            'cron',
            day_of_week='sun',
            hour=3,
            minute=0,
            args=[app],
            id='cleanup_notifications'
        )
        
        scheduler.start()
        print("Scheduler started!")


def stop_scheduler():
    """Остановить планировщик"""
    if scheduler.running:
        scheduler.shutdown()
        print("Scheduler stopped!")
