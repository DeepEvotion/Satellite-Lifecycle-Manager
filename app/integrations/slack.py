import requests
import json
from flask import current_app
from app.models import SystemInstance, Event, User


class SlackIntegration:
    """Интеграция со Slack"""
    
    def __init__(self, webhook_url=None, bot_token=None):
        self.webhook_url = webhook_url or current_app.config.get('SLACK_WEBHOOK_URL')
        self.bot_token = bot_token or current_app.config.get('SLACK_BOT_TOKEN')
        self.base_url = 'https://slack.com/api'
    
    def send_message(self, channel, text, attachments=None, blocks=None):
        """Отправить сообщение в Slack"""
        if self.webhook_url:
            return self._send_webhook_message(text, attachments, blocks)
        elif self.bot_token:
            return self._send_api_message(channel, text, attachments, blocks)
        else:
            raise ValueError("No Slack credentials configured")
    
    def _send_webhook_message(self, text, attachments=None, blocks=None):
        """Отправка через Webhook"""
        payload = {'text': text}
        if attachments:
            payload['attachments'] = attachments
        if blocks:
            payload['blocks'] = blocks
        
        try:
            response = requests.post(
                self.webhook_url,
                data=json.dumps(payload),
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            return response.status_code == 200
        except Exception as e:
            current_app.logger.error(f"Slack webhook error: {e}")
            return False
    
    def _send_api_message(self, channel, text, attachments=None, blocks=None):
        """Отправка через API"""
        headers = {
            'Authorization': f'Bearer {self.bot_token}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'channel': channel,
            'text': text
        }
        if attachments:
            payload['attachments'] = attachments
        if blocks:
            payload['blocks'] = blocks
        
        try:
            response = requests.post(
                f'{self.base_url}/chat.postMessage',
                headers=headers,
                data=json.dumps(payload),
                timeout=10
            )
            return response.json().get('ok', False)
        except Exception as e:
            current_app.logger.error(f"Slack API error: {e}")
            return False
    
    def notify_system_event(self, system_id, event_description, user_id=None):
        """Уведомление о событии системы"""
        system = SystemInstance.query.get(system_id)
        if not system:
            return False
        
        user = User.query.get(user_id) if user_id else None
        user_name = user.username if user else "Система"
        
        text = f"🛰️ Событие системы {system.serial_number}"
        
        attachments = [{
            "color": "good" if "success" in event_description.lower() else "warning",
            "fields": [
                {
                    "title": "Система",
                    "value": f"{system.serial_number} ({system.system_type.name})",
                    "short": True
                },
                {
                    "title": "Статус",
                    "value": system.status,
                    "short": True
                },
                {
                    "title": "Событие",
                    "value": event_description,
                    "short": False
                },
                {
                    "title": "Пользователь",
                    "value": user_name,
                    "short": True
                }
            ],
            "footer": "Satellite Lifecycle",
            "ts": int(system.created_at.timestamp())
        }]
        
        return self.send_message("#satellite-alerts", text, attachments=attachments)
    
    def notify_system_status_change(self, system_id, old_status, new_status, user_id=None):
        """Уведомление об изменении статуса системы"""
        system = SystemInstance.query.get(system_id)
        if not system:
            return False
        
        user = User.query.get(user_id) if user_id else None
        user_name = user.username if user else "Система"
        
        # Определяем цвет по статусу
        color_map = {
            'active': 'good',
            'maintenance': 'warning',
            'inactive': 'danger',
            'decommissioned': '#808080'
        }
        
        text = f"🔄 Изменение статуса системы {system.serial_number}"
        
        attachments = [{
            "color": color_map.get(new_status, "warning"),
            "fields": [
                {
                    "title": "Система",
                    "value": f"{system.serial_number} ({system.system_type.name})",
                    "short": True
                },
                {
                    "title": "Изменение статуса",
                    "value": f"{old_status} → {new_status}",
                    "short": True
                },
                {
                    "title": "Изменил",
                    "value": user_name,
                    "short": True
                }
            ],
            "footer": "Satellite Lifecycle"
        }]
        
        return self.send_message("#satellite-status", text, attachments=attachments)
    
    def notify_critical_event(self, system_id, event_description, severity="high"):
        """Уведомление о критическом событии"""
        system = SystemInstance.query.get(system_id)
        if not system:
            return False
        
        emoji_map = {
            'critical': '🚨',
            'high': '⚠️',
            'medium': '🔶',
            'low': 'ℹ️'
        }
        
        text = f"{emoji_map.get(severity, '⚠️')} КРИТИЧЕСКОЕ СОБЫТИЕ: {system.serial_number}"
        
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"Критическое событие системы {system.serial_number}"
                }
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Система:*\n{system.serial_number}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Тип:*\n{system.system_type.name}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Статус:*\n{system.status}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Критичность:*\n{severity.upper()}"
                    }
                ]
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Описание события:*\n{event_description}"
                }
            },
            {
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "text": {
                            "type": "plain_text",
                            "text": "Открыть систему"
                        },
                        "url": f"{current_app.config.get('BASE_URL', '')}/systems/{system.id}",
                        "style": "primary"
                    }
                ]
            }
        ]
        
        return self.send_message("#satellite-critical", text, blocks=blocks)
    
    def get_channels(self):
        """Получить список каналов"""
        if not self.bot_token:
            return []
        
        headers = {
            'Authorization': f'Bearer {self.bot_token}',
            'Content-Type': 'application/json'
        }
        
        try:
            response = requests.get(
                f'{self.base_url}/conversations.list',
                headers=headers,
                timeout=10
            )
            data = response.json()
            if data.get('ok'):
                return data.get('channels', [])
        except Exception as e:
            current_app.logger.error(f"Slack channels error: {e}")
        
        return []