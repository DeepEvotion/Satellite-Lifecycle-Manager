import requests
import json
from base64 import b64encode
from flask import current_app
from app.models import SystemInstance, Event, User


class JiraIntegration:
    """Интеграция с JIRA"""
    
    def __init__(self, server_url=None, username=None, api_token=None):
        self.server_url = server_url or current_app.config.get('JIRA_SERVER_URL')
        self.username = username or current_app.config.get('JIRA_USERNAME')
        self.api_token = api_token or current_app.config.get('JIRA_API_TOKEN')
        
        if self.username and self.api_token:
            credentials = f"{self.username}:{self.api_token}"
            self.auth_header = b64encode(credentials.encode()).decode()
        else:
            self.auth_header = None
    
    def _make_request(self, method, endpoint, data=None):
        """Выполнить запрос к JIRA API"""
        if not self.auth_header:
            raise ValueError("JIRA credentials not configured")
        
        headers = {
            'Authorization': f'Basic {self.auth_header}',
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }
        
        url = f"{self.server_url}/rest/api/3/{endpoint}"
        
        try:
            if method.upper() == 'GET':
                response = requests.get(url, headers=headers, timeout=30)
            elif method.upper() == 'POST':
                response = requests.post(url, headers=headers, data=json.dumps(data), timeout=30)
            elif method.upper() == 'PUT':
                response = requests.put(url, headers=headers, data=json.dumps(data), timeout=30)
            else:
                raise ValueError(f"Unsupported method: {method}")
            
            response.raise_for_status()
            return response.json() if response.content else {}
        
        except requests.exceptions.RequestException as e:
            current_app.logger.error(f"JIRA API error: {e}")
            raise
    
    def create_issue(self, project_key, summary, description, issue_type="Task", priority="Medium"):
        """Создать задачу в JIRA"""
        issue_data = {
            "fields": {
                "project": {"key": project_key},
                "summary": summary,
                "description": {
                    "type": "doc",
                    "version": 1,
                    "content": [
                        {
                            "type": "paragraph",
                            "content": [
                                {
                                    "type": "text",
                                    "text": description
                                }
                            ]
                        }
                    ]
                },
                "issuetype": {"name": issue_type},
                "priority": {"name": priority}
            }
        }
        
        result = self._make_request('POST', 'issue', issue_data)
        return result
    
    def create_system_issue(self, system_id, issue_type="Bug", priority="High", description_override=None):
        """Создать задачу для системы"""
        system = SystemInstance.query.get(system_id)
        if not system:
            raise ValueError("System not found")
        
        project_key = current_app.config.get('JIRA_PROJECT_KEY', 'SAT')
        
        summary = f"Проблема с системой {system.serial_number}"
        
        if description_override:
            description = description_override
        else:
            # Получаем последние события для контекста
            recent_events = Event.query.filter_by(
                system_instance_id=system_id
            ).order_by(Event.timestamp.desc()).limit(5).all()
            
            description = f"""
Система: {system.serial_number}
Тип системы: {system.system_type.name}
Текущий статус: {system.status}
Дата создания: {system.created_at.strftime('%d.%m.%Y %H:%M')}

Последние события:
"""
            
            for event in recent_events:
                description += f"• {event.timestamp.strftime('%d.%m.%Y %H:%M')} - {event.description}\n"
            
            description += f"""

Ссылка на систему: {current_app.config.get('BASE_URL', '')}/systems/{system.id}
            """
        
        return self.create_issue(
            project_key=project_key,
            summary=summary,
            description=description,
            issue_type=issue_type,
            priority=priority
        )
    
    def create_maintenance_issue(self, system_id, maintenance_type="Scheduled", due_date=None):
        """Создать задачу на обслуживание"""
        system = SystemInstance.query.get(system_id)
        if not system:
            raise ValueError("System not found")
        
        project_key = current_app.config.get('JIRA_PROJECT_KEY', 'SAT')
        
        summary = f"Обслуживание системы {system.serial_number} ({maintenance_type})"
        
        description = f"""
Тип обслуживания: {maintenance_type}
Система: {system.serial_number}
Тип системы: {system.system_type.name}
Текущий статус: {system.status}

Задачи обслуживания:
• Проверка всех параметров системы
• Диагностика компонентов
• Обновление документации
• Тестирование функциональности

Ссылка на систему: {current_app.config.get('BASE_URL', '')}/systems/{system.id}
        """
        
        issue_data = {
            "fields": {
                "project": {"key": project_key},
                "summary": summary,
                "description": {
                    "type": "doc",
                    "version": 1,
                    "content": [
                        {
                            "type": "paragraph",
                            "content": [
                                {
                                    "type": "text",
                                    "text": description
                                }
                            ]
                        }
                    ]
                },
                "issuetype": {"name": "Task"},
                "priority": {"name": "Medium"},
                "labels": ["maintenance", "satellite", system.system_type.name.lower().replace(' ', '-')]
            }
        }
        
        # Добавляем дату выполнения если указана
        if due_date:
            issue_data["fields"]["duedate"] = due_date.strftime('%Y-%m-%d')
        
        return self._make_request('POST', 'issue', issue_data)
    
    def update_issue_status(self, issue_key, status):
        """Обновить статус задачи"""
        # Получаем доступные переходы
        transitions = self._make_request('GET', f'issue/{issue_key}/transitions')
        
        # Ищем нужный переход
        transition_id = None
        for transition in transitions.get('transitions', []):
            if transition['to']['name'].lower() == status.lower():
                transition_id = transition['id']
                break
        
        if not transition_id:
            raise ValueError(f"Transition to status '{status}' not found")
        
        transition_data = {
            "transition": {"id": transition_id}
        }
        
        return self._make_request('POST', f'issue/{issue_key}/transitions', transition_data)
    
    def add_comment(self, issue_key, comment):
        """Добавить комментарий к задаче"""
        comment_data = {
            "body": {
                "type": "doc",
                "version": 1,
                "content": [
                    {
                        "type": "paragraph",
                        "content": [
                            {
                                "type": "text",
                                "text": comment
                            }
                        ]
                    }
                ]
            }
        }
        
        return self._make_request('POST', f'issue/{issue_key}/comment', comment_data)
    
    def get_project_issues(self, project_key, max_results=50):
        """Получить задачи проекта"""
        jql = f'project = "{project_key}" ORDER BY created DESC'
        
        params = {
            'jql': jql,
            'maxResults': max_results,
            'fields': 'summary,status,priority,assignee,created,updated'
        }
        
        # Формируем URL с параметрами
        query_string = '&'.join([f"{k}={v}" for k, v in params.items()])
        endpoint = f'search?{query_string}'
        
        return self._make_request('GET', endpoint)
    
    def create_critical_incident(self, system_id, incident_description, severity="Critical"):
        """Создать критический инцидент"""
        system = SystemInstance.query.get(system_id)
        if not system:
            raise ValueError("System not found")
        
        project_key = current_app.config.get('JIRA_PROJECT_KEY', 'SAT')
        
        summary = f"🚨 КРИТИЧЕСКИЙ ИНЦИДЕНТ: {system.serial_number}"
        
        description = f"""
КРИТИЧЕСКИЙ ИНЦИДЕНТ СИСТЕМЫ

Система: {system.serial_number}
Тип системы: {system.system_type.name}
Текущий статус: {system.status}
Время инцидента: {Event.query.filter_by(system_instance_id=system_id).order_by(Event.timestamp.desc()).first().timestamp.strftime('%d.%m.%Y %H:%M') if Event.query.filter_by(system_instance_id=system_id).first() else 'Неизвестно'}

ОПИСАНИЕ ИНЦИДЕНТА:
{incident_description}

ТРЕБУЕМЫЕ ДЕЙСТВИЯ:
• Немедленная диагностика системы
• Определение причины инцидента
• Принятие мер по устранению
• Уведомление заинтересованных сторон
• Документирование решения

Ссылка на систему: {current_app.config.get('BASE_URL', '')}/systems/{system.id}
        """
        
        issue_data = {
            "fields": {
                "project": {"key": project_key},
                "summary": summary,
                "description": {
                    "type": "doc",
                    "version": 1,
                    "content": [
                        {
                            "type": "paragraph",
                            "content": [
                                {
                                    "type": "text",
                                    "text": description
                                }
                            ]
                        }
                    ]
                },
                "issuetype": {"name": "Bug"},
                "priority": {"name": "Highest"},
                "labels": ["critical", "incident", "satellite", system.serial_number.lower()]
            }
        }
        
        return self._make_request('POST', 'issue', issue_data)
    
    def sync_system_status(self, system_id, jira_issue_key):
        """Синхронизировать статус системы с JIRA"""
        try:
            # Получаем информацию о задаче
            issue = self._make_request('GET', f'issue/{jira_issue_key}')
            jira_status = issue['fields']['status']['name'].lower()
            
            # Маппинг статусов JIRA на статусы системы
            status_mapping = {
                'to do': 'inactive',
                'in progress': 'maintenance',
                'done': 'active',
                'closed': 'active'
            }
            
            new_system_status = status_mapping.get(jira_status)
            
            if new_system_status:
                system = SystemInstance.query.get(system_id)
                if system and system.status != new_system_status:
                    old_status = system.status
                    system.status = new_system_status
                    
                    # Создаем событие об изменении статуса
                    event = Event(
                        system_instance_id=system_id,
                        description=f"Статус изменен автоматически из JIRA: {old_status} → {new_system_status}",
                        created_by_user_id=1  # Системный пользователь
                    )
                    
                    from app import db
                    db.session.add(event)
                    db.session.commit()
                    
                    return True
            
            return False
            
        except Exception as e:
            current_app.logger.error(f"JIRA sync error: {e}")
            return False