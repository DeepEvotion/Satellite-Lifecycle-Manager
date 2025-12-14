# 🛰️ Satellite Lifecycle Manager

<div align="center">

![Python](https://img.shields.io/badge/Python-3.8+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-2.0+-000000?style=for-the-badge&logo=flask&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Production%20Ready-brightgreen?style=for-the-badge)

### 🚀 Система управления жизненным циклом бортовых систем спутников

[Возможности](#-возможности) •
[Установка](#-установка) •
[Быстрый старт](#-быстрый-старт) •
[API](#-api) •
[Документация](#-документация)

---

</div>

## 📋 О проекте

**Satellite Lifecycle Manager** — комплексная система для управления жизненным циклом бортовых систем спутников с машинным обучением для предсказания отказов, real-time обновлениями через WebSockets и расширенной аналитикой.

<br>

## ✨ Возможности

<table>
<tr>
<td width="50%">

### 🔧 Базовые функции

<table>
<tr><td>📦</td><td><b>Типы систем</b></td><td>Управление типами и параметрами</td></tr>
<tr><td>🔢</td><td><b>Экземпляры</b></td><td>Отслеживание конкретных систем</td></tr>
<tr><td>📝</td><td><b>События</b></td><td>Журналирование всех изменений</td></tr>
<tr><td>👥</td><td><b>Роли</b></td><td>Admin / Senior / Junior Engineer</td></tr>
<tr><td>🔍</td><td><b>Поиск</b></td><td>Фильтрация и поиск систем</td></tr>
</table>

</td>
<td width="50%">

### 🚀 Расширенные функции

<table>
<tr><td>🤖</td><td><b>ML</b></td><td>Предсказание отказов систем</td></tr>
<tr><td>⚡</td><td><b>WebSockets</b></td><td>Real-time обновления</td></tr>
<tr><td>🔌</td><td><b>REST API</b></td><td>Полноценный API + Swagger</td></tr>
<tr><td>📚</td><td><b>Wiki</b></td><td>База знаний с версиями</td></tr>
<tr><td>💬</td><td><b>Комментарии</b></td><td>Обсуждения систем</td></tr>
</table>

</td>
</tr>
</table>

<table>
<tr>
<td width="50%">

### 📊 Аналитика и визуализация

<table>
<tr><td>🔔</td><td><b>Уведомления</b></td><td>Система алертов</td></tr>
<tr><td>📈</td><td><b>Аналитика</b></td><td>Дашборды и графики</td></tr>
<tr><td>📋</td><td><b>Kanban</b></td><td>Визуальное управление</td></tr>
<tr><td>📅</td><td><b>Календарь</b></td><td>Планирование событий</td></tr>
</table>

</td>
<td width="50%">

### 🆕 Новое в v7.0

<table>
<tr><td>🔐</td><td><b>Права доступа</b></td><td>Row-level security</td></tr>
<tr><td>📋</td><td><b>Шаблоны</b></td><td>Быстрое создание систем</td></tr>
<tr><td>🏷️</td><td><b>Теги</b></td><td>Категоризация систем</td></tr>
<tr><td>⭐</td><td><b>Избранное</b></td><td>Персональные списки</td></tr>
<tr><td>📸</td><td><b>Snapshots</b></td><td>Версионирование состояния</td></tr>
<tr><td>🔄</td><td><b>Workflow</b></td><td>Автоматизация процессов</td></tr>
</table>

</td>
</tr>
</table>

<br>

## 🛠️ Технологии

<div align="center">

<table>
<tr>
<th>🔙 Backend</th>
<th>🎨 Frontend</th>
<th>🧠 ML</th>
<th>💾 Database</th>
</tr>
<tr>
<td align="center">
<img src="https://img.shields.io/badge/Flask-000000?style=flat-square&logo=flask&logoColor=white" /><br>
<img src="https://img.shields.io/badge/SQLAlchemy-D71F00?style=flat-square&logo=sqlalchemy&logoColor=white" /><br>
<img src="https://img.shields.io/badge/Socket.IO-010101?style=flat-square&logo=socketdotio&logoColor=white" /><br>
<img src="https://img.shields.io/badge/APScheduler-4B8BBE?style=flat-square&logoColor=white" />
</td>
<td align="center">
<img src="https://img.shields.io/badge/Bootstrap_5-7952B3?style=flat-square&logo=bootstrap&logoColor=white" /><br>
<img src="https://img.shields.io/badge/jQuery-0769AD?style=flat-square&logo=jquery&logoColor=white" /><br>
<img src="https://img.shields.io/badge/Chart.js-FF6384?style=flat-square&logo=chartdotjs&logoColor=white" /><br>
<img src="https://img.shields.io/badge/FullCalendar-4285F4?style=flat-square&logoColor=white" />
</td>
<td align="center">
<img src="https://img.shields.io/badge/Scikit--learn-F7931E?style=flat-square&logo=scikitlearn&logoColor=white" /><br>
<img src="https://img.shields.io/badge/Pandas-150458?style=flat-square&logo=pandas&logoColor=white" /><br>
<img src="https://img.shields.io/badge/NumPy-013243?style=flat-square&logo=numpy&logoColor=white" />
</td>
<td align="center">
<img src="https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white" /><br>
<img src="https://img.shields.io/badge/PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white" />
</td>
</tr>
</table>

</div>

<br>

## 📦 Установка

<details>
<summary><b>📋 Требования</b></summary>

- Python 3.8+
- pip
- Git

</details>

```bash
# 1. Клонировать репозиторий
git clone https://github.com/yourusername/satellite-lifecycle-manager.git
cd satellite-lifecycle-manager

# 2. Создать виртуальное окружение
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate

# 3. Установить зависимости
pip install -r requirements.txt

# 4. Запустить приложение
python run.py
```

<br>

## 🚀 Быстрый старт

После запуска приложение доступно: **http://127.0.0.1:5000**

<div align="center">

### 👤 Тестовые пользователи

<table>
<tr>
<th>👤 Логин</th>
<th>🔑 Пароль</th>
<th>🎭 Роль</th>
<th>🔓 Права</th>
</tr>
<tr>
<td><code>admin</code></td>
<td><code>admin123</code></td>
<td>🔴 Администратор</td>
<td>Полный доступ</td>
</tr>
<tr>
<td><code>senior</code></td>
<td><code>senior123</code></td>
<td>🟠 Старший инженер</td>
<td>Управление системами</td>
</tr>
<tr>
<td><code>junior</code></td>
<td><code>junior123</code></td>
<td>🟢 Младший инженер</td>
<td>Добавление событий</td>
</tr>
</table>

</div>

<br>

## 🔌 API

<details>
<summary><b>📡 REST API v1</b></summary>

Документация Swagger: `http://127.0.0.1:5000/api/v1/docs`

```bash
GET  /api/v1/systems           # Список систем
POST /api/v1/systems           # Создать систему
GET  /api/v1/systems/{id}      # Получить систему
POST /api/v1/systems/{id}/events  # Добавить событие
GET  /api/v1/stats             # Статистика
```

</details>

<details>
<summary><b>⚡ WebSocket события</b></summary>

```javascript
const socket = io('http://127.0.0.1:5000');

socket.emit('join_system', {system_id: 1});

socket.on('new_event', (data) => {
    console.log('Новое событие:', data);
});
```

</details>

<br>

## 📊 Статусы систем

```mermaid
graph LR
    A[🎨 Проектирование] --> B[🏭 Производство]
    B --> C[🧪 Тестирование]
    B --> A
    C --> D[✅ Готова]
    C --> B
    D --> E[🚀 В эксплуатации]
    D --> C
    E --> F[📦 Списана]
```

<br>

## 🔐 Безопасность

<div align="center">

| Функция | Статус | Описание |
|:-------:|:------:|:---------|
| CSRF защита | ✅ | Flask-WTF токены |
| Хеширование | ✅ | Werkzeug security |
| Row-level | ✅ | Права на уровне данных |
| Аудит | ✅ | Логирование всех действий |
| Валидация | ✅ | WTForms проверки |

</div>

<br>

## 📁 Структура проекта

```
📦 satellite-lifecycle-manager
├── 📂 app/
│   ├── 📄 __init__.py      # Инициализация Flask
│   ├── 📄 models.py        # 27 моделей SQLAlchemy
│   ├── 📂 routes/          # 21 blueprint
│   ├── 📂 templates/       # 80+ HTML шаблонов
│   ├── 📂 ml/              # ML модуль
│   └── 📂 sockets/         # WebSocket события
├── 📂 tests/               # Тесты
├── 📄 config.json          # Конфигурация
├── 📄 requirements.txt     # Зависимости
└── 📄 run.py               # Точка входа
```

<br>

## 🧪 Тестирование

```bash
pytest                      # Все тесты
pytest --cov=app tests/     # С покрытием
```

<br>

## 📝 Лицензия

Распространяется под лицензией MIT. См. файл [LICENSE](LICENSE).

<br>

## 🤝 Вклад в проект

1. 🍴 Fork репозитория
2. 🌿 Создать branch (`git checkout -b feature/Amazing`)
3. 💾 Commit (`git commit -m 'Add Amazing'`)
4. 📤 Push (`git push origin feature/Amazing`)
5. 🔀 Открыть Pull Request

---

<div align="center">

### ⭐ Если проект полезен, поставьте звезду! ⭐

<br>

Made with ❤️ for satellite systems management

<br>

[![GitHub stars](https://img.shields.io/github/stars/yourusername/satellite-lifecycle-manager?style=social)](https://github.com/yourusername/satellite-lifecycle-manager)

</div>
