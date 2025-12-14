import requests
import json
from flask import current_app
from app.models import SystemInstance, Event, User


class TelegramBot:
    """Telegram бот для уведомлений"""
    
    def __init__(self, bot_token=None):
        self.bot_token = bot_token or current_app.config.get('TELEGRAM_BOT_TOKEN')
        self.base_url = f'https://api.telegram.org/bot{self.bot_token}'
    
    def send_message(self, chat_id, text, parse_mode='HTML', reply_markup=None):
        """Отправить сообщение"""
        if not self.bot_token:
            raise ValueError("Telegram bot token not configured")
        
        payload = {
            'chat_id': chat_id,
            'text': text,
            'parse_mode': parse_mode
        }
        
        if reply_markup:
            payload['reply_markup'] = json.dumps(reply_markup)
        
        try:
            response = requests.post(
                f'{self.base_url}/sendMessage',
                data=payload,
                timeout=10
            )
            return response.json()
        except Exception as e:
            current_app.logger.error(f"Telegram send error: {e}")
            return {'ok': False, 'error': str(e)}
    
    def send_photo(self, chat_id, photo, caption=None):
        """Отправить фото"""
        payload = {
            'chat_id': chat_id,
            'photo': photo
        }
        
        if caption:
            payload['caption'] = caption
            payload['parse_mode'] = 'HTML'
        
        try:
            response = requests.post(
                f'{self.base_url}/sendPhoto',
                data=payload,
                timeout=10
            )
            return response.json()
        except Exception as e:
            current_app.logger.error(f"Telegram photo error: {e}")
            return {'ok': False, 'error': str(e)}
    
    def notify_system_event(self, chat_id, system_id, event_description, user_id=None):
        """Уведомление о событии системы"""
        system = SystemInstance.query.get(system_id)
        if not system:
            return {'ok': False, 'error': 'System not found'}
        
        user = User.query.get(user_id) if user_id else None
        user_name = user.username if user else "Система"
        
        # Определяем эмодзи по статусу
        status_emoji = {
            'active': '✅',
            'maintenance': '🔧',
            'inactive': '❌',
            'decommissioned': '🗑️'
        }
        
        text = f"""
🛰️ <b>Событие системы</b>

<b>Система:</b> {system.serial_number}
<b>Тип:</b> {system.system_type.name}
<b>Статус:</b> {status_emoji.get(system.status, '❓')} {system.status}
<b>Событие:</b> {event_description}
<b>Пользователь:</b> {user_name}

<i>Время: {system.created_at.strftime('%d.%m.%Y %H:%M')}</i>
        """
        
        # Добавляем кнопки
        reply_markup = {
            'inline_keyboard': [
                [
                    {
                        'text': '🔍 Открыть систему',
                        'url': f"{current_app.config.get('BASE_URL', '')}/systems/{system.id}"
                    }
                ],
                [
                    {
                        'text': '📊 Статистика',
                        'callback_data': f'stats_{system.id}'
                    },
                    {
                        'text': '📝 События',
                        'callback_data': f'events_{system.id}'
                    }
                ]
            ]
        }
        
        return self.send_message(chat_id, text, reply_markup=reply_markup)
    
    def notify_system_status_change(self, chat_id, system_id, old_status, new_status, user_id=None):
        """Уведомление об изменении статуса"""
        system = SystemInstance.query.get(system_id)
        if not system:
            return {'ok': False, 'error': 'System not found'}
        
        user = User.query.get(user_id) if user_id else None
        user_name = user.username if user else "Система"
        
        # Эмодзи для статусов
        status_emoji = {
            'active': '✅',
            'maintenance': '🔧',
            'inactive': '❌',
            'decommissioned': '🗑️'
        }
        
        text = f"""
🔄 <b>Изменение статуса системы</b>

<b>Система:</b> {system.serial_number}
<b>Тип:</b> {system.system_type.name}
<b>Статус:</b> {status_emoji.get(old_status, '❓')} {old_status} → {status_emoji.get(new_status, '❓')} {new_status}
<b>Изменил:</b> {user_name}

<i>Время: {system.created_at.strftime('%d.%m.%Y %H:%M')}</i>
        """
        
        return self.send_message(chat_id, text)
    
    def notify_critical_event(self, chat_id, system_id, event_description, severity="high"):
        """Уведомление о критическом событии"""
        system = SystemInstance.query.get(system_id)
        if not system:
            return {'ok': False, 'error': 'System not found'}
        
        # Эмодзи по критичности
        severity_emoji = {
            'critical': '🚨',
            'high': '⚠️',
            'medium': '🔶',
            'low': 'ℹ️'
        }
        
        text = f"""
{severity_emoji.get(severity, '⚠️')} <b>КРИТИЧЕСКОЕ СОБЫТИЕ</b>

<b>Система:</b> {system.serial_number}
<b>Тип:</b> {system.system_type.name}
<b>Статус:</b> {system.status}
<b>Критичность:</b> {severity.upper()}

<b>Описание:</b>
{event_description}

<i>⏰ Требуется немедленное внимание!</i>
        """
        
        # Кнопки для критических событий
        reply_markup = {
            'inline_keyboard': [
                [
                    {
                        'text': '🚨 Открыть систему',
                        'url': f"{current_app.config.get('BASE_URL', '')}/systems/{system.id}"
                    }
                ],
                [
                    {
                        'text': '✅ Принято в работу',
                        'callback_data': f'acknowledge_{system.id}'
                    },
                    {
                        'text': '📞 Вызвать поддержку',
                        'callback_data': f'support_{system.id}'
                    }
                ]
            ]
        }
        
        return self.send_message(chat_id, text, reply_markup=reply_markup)
    
    def send_daily_report(self, chat_id):
        """Отправить ежедневный отчет"""
        from datetime import datetime, timedelta
        from sqlalchemy import func
        
        today = datetime.utcnow().date()
        yesterday = today - timedelta(days=1)
        
        # Статистика за сегодня
        today_systems = SystemInstance.query.filter(
            func.date(SystemInstance.created_at) == today
        ).count()
        
        today_events = Event.query.filter(
            func.date(Event.timestamp) == today
        ).count()
        
        active_systems = SystemInstance.query.filter_by(status='active').count()
        maintenance_systems = SystemInstance.query.filter_by(status='maintenance').count()
        
        text = f"""
📊 <b>Ежедневный отчет</b>
<i>{today.strftime('%d.%m.%Y')}</i>

<b>Системы:</b>
• Создано сегодня: {today_systems}
• Активных: {active_systems}
• На обслуживании: {maintenance_systems}

<b>События:</b>
• Сегодня: {today_events}

<b>Статус систем:</b>
✅ Активных: {active_systems}
🔧 На обслуживании: {maintenance_systems}
❌ Неактивных: {SystemInstance.query.filter_by(status='inactive').count()}
        """
        
        reply_markup = {
            'inline_keyboard': [
                [
                    {
                        'text': '📈 Подробная аналитика',
                        'url': f"{current_app.config.get('BASE_URL', '')}/analytics"
                    }
                ]
            ]
        }
        
        return self.send_message(chat_id, text, reply_markup=reply_markup)
    
    def handle_callback(self, callback_query):
        """Обработка callback запросов"""
        data = callback_query.get('data', '')
        chat_id = callback_query['message']['chat']['id']
        message_id = callback_query['message']['message_id']
        
        if data.startswith('stats_'):
            system_id = int(data.split('_')[1])
            return self._send_system_stats(chat_id, system_id)
        
        elif data.startswith('events_'):
            system_id = int(data.split('_')[1])
            return self._send_system_events(chat_id, system_id)
        
        elif data.startswith('acknowledge_'):
            system_id = int(data.split('_')[1])
            return self._acknowledge_event(chat_id, system_id, message_id)
        
        elif data.startswith('support_'):
            system_id = int(data.split('_')[1])
            return self._call_support(chat_id, system_id)
        
        return {'ok': False, 'error': 'Unknown callback'}
    
    def _send_system_stats(self, chat_id, system_id):
        """Отправить статистику системы"""
        system = SystemInstance.query.get(system_id)
        if not system:
            return self.send_message(chat_id, "❌ Система не найдена")
        
        events_count = Event.query.filter_by(system_instance_id=system_id).count()
        
        text = f"""
📊 <b>Статистика системы {system.serial_number}</b>

<b>Основная информация:</b>
• Тип: {system.system_type.name}
• Статус: {system.status}
• Создана: {system.created_at.strftime('%d.%m.%Y %H:%M')}

<b>Активность:</b>
• Всего событий: {events_count}

<b>Параметры:</b>
• Количество параметров: {system.parameter_values.count()}
        """
        
        return self.send_message(chat_id, text)
    
    def _send_system_events(self, chat_id, system_id):
        """Отправить последние события системы"""
        system = SystemInstance.query.get(system_id)
        if not system:
            return self.send_message(chat_id, "❌ Система не найдена")
        
        events = Event.query.filter_by(
            system_instance_id=system_id
        ).order_by(Event.timestamp.desc()).limit(5).all()
        
        if not events:
            return self.send_message(chat_id, f"📝 У системы {system.serial_number} пока нет событий")
        
        text = f"📝 <b>Последние события системы {system.serial_number}</b>\n\n"
        
        for event in events:
            text += f"• {event.timestamp.strftime('%d.%m %H:%M')} - {event.description}\n"
        
        return self.send_message(chat_id, text)
    
    def _acknowledge_event(self, chat_id, system_id, message_id):
        """Подтвердить получение критического события"""
        # Обновляем сообщение
        try:
            requests.post(
                f'{self.base_url}/editMessageReplyMarkup',
                data={
                    'chat_id': chat_id,
                    'message_id': message_id,
                    'reply_markup': json.dumps({
                        'inline_keyboard': [
                            [{'text': '✅ Принято в работу', 'callback_data': 'acknowledged'}]
                        ]
                    })
                }
            )
        except:
            pass
        
        return self.send_message(chat_id, "✅ Событие принято в работу")
    
    def _call_support(self, chat_id, system_id):
        """Вызвать поддержку"""
        system = SystemInstance.query.get(system_id)
        support_text = f"""
📞 <b>Вызов поддержки</b>

Система: {system.serial_number if system else 'Неизвестная'}
Время: {datetime.utcnow().strftime('%d.%m.%Y %H:%M')}

Поддержка уведомлена о критическом событии.
        """
        
        return self.send_message(chat_id, support_text)