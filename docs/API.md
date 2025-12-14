# 🔌 API Documentation

## REST API v1

Base URL: `/api/v1/`

### Аутентификация

API использует сессионную аутентификацию. Для доступа необходимо авторизоваться через веб-интерфейс.

---

## 📦 Системы

### Получить список систем

```http
GET /api/v1/systems
```

**Параметры запроса:**
| Параметр | Тип | Описание |
|----------|-----|----------|
| page | int | Номер страницы (default: 1) |
| per_page | int | Элементов на странице (default: 20) |
| status | string | Фильтр по статусу |
| type_id | int | Фильтр по типу системы |

**Ответ:**
```json
{
  "systems": [
    {
      "id": 1,
      "serial_number": "SAT-001",
      "status": "operational",
      "system_type": {
        "id": 1,
        "name": "Power System"
      },
      "created_at": "2025-01-15T10:30:00Z"
    }
  ],
  "total": 100,
  "page": 1,
  "per_page": 20
}
```

### Получить систему по ID

```http
GET /api/v1/systems/{id}
```

**Ответ:**
```json
{
  "id": 1,
  "serial_number": "SAT-001",
  "status": "operational",
  "system_type": {
    "id": 1,
    "name": "Power System"
  },
  "parameters": [
    {
      "name": "voltage",
      "value": "28.5",
      "data_type": "float"
    }
  ],
  "events_count": 15,
  "created_at": "2025-01-15T10:30:00Z"
}
```

### Создать систему

```http
POST /api/v1/systems
```

**Тело запроса:**
```json
{
  "system_type_id": 1,
  "serial_number": "SAT-002",
  "parameters": {
    "voltage": "28.0",
    "current": "5.0"
  }
}
```

### Добавить событие

```http
POST /api/v1/systems/{id}/events
```

**Тело запроса:**
```json
{
  "description": "Плановая проверка системы"
}
```

---

## 📋 Типы систем

### Получить список типов

```http
GET /api/v1/system-types
```

### Получить параметры типа

```http
GET /api/v1/system-types/{id}/parameters
```

---

## 📊 Статистика

### Общая статистика

```http
GET /api/v1/stats
```

**Ответ:**
```json
{
  "total_systems": 150,
  "total_events": 1250,
  "systems_by_status": {
    "operational": 100,
    "testing": 30,
    "design": 20
  },
  "recent_events": 45
}
```

---

## ⚡ WebSocket API

### Подключение

```javascript
const socket = io('http://127.0.0.1:5000');
```

### События

| Событие | Описание |
|---------|----------|
| `connect` | Подключение установлено |
| `disconnect` | Отключение |
| `join_system` | Подписка на обновления системы |
| `leave_system` | Отписка от системы |
| `new_event` | Новое событие в системе |
| `parameter_changed` | Изменение параметра |
| `notification` | Уведомление |

### Пример использования

```javascript
// Подключение
socket.on('connect', () => {
    console.log('Connected');
});

// Подписка на систему
socket.emit('join_system', { system_id: 1 });

// Получение событий
socket.on('new_event', (data) => {
    console.log('New event:', data);
});

// Получение уведомлений
socket.on('notification', (data) => {
    console.log('Notification:', data);
});
```

---

## 🔐 Коды ошибок

| Код | Описание |
|-----|----------|
| 400 | Неверный запрос |
| 401 | Не авторизован |
| 403 | Доступ запрещен |
| 404 | Не найдено |
| 500 | Внутренняя ошибка сервера |

**Формат ошибки:**
```json
{
  "error": "Not found",
  "message": "System with id 999 not found"
}
```
