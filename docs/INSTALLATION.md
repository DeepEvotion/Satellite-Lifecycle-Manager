# 📦 Руководство по установке

## Требования

- Python 3.8 или выше
- pip (менеджер пакетов Python)
- Git

## Быстрая установка

### Windows

```powershell
# Клонировать репозиторий
git clone https://github.com/yourusername/satellite-lifecycle-manager.git
cd satellite-lifecycle-manager

# Создать виртуальное окружение
python -m venv venv
venv\Scripts\activate

# Установить зависимости
pip install -r requirements.txt

# Запустить
python run.py
```

### Linux / macOS

```bash
# Клонировать репозиторий
git clone https://github.com/yourusername/satellite-lifecycle-manager.git
cd satellite-lifecycle-manager

# Создать виртуальное окружение
python3 -m venv venv
source venv/bin/activate

# Установить зависимости
pip install -r requirements.txt

# Запустить
python run.py
```

## Конфигурация

Отредактируйте `config.json`:

```json
{
    "database": {
        "type": "sqlite",
        "sqlite": {
            "path": "satellite_lifecycle.db"
        }
    },
    "server": {
        "host": "127.0.0.1",
        "port": 5000,
        "debug": false
    },
    "secret_key": "your-secret-key-here"
}
```

### Использование PostgreSQL

```json
{
    "database": {
        "type": "postgresql",
        "postgresql": {
            "host": "localhost",
            "port": 5432,
            "database": "satellite_db",
            "user": "postgres",
            "password": "password"
        }
    }
}
```

## Production развертывание

### С Gunicorn

```bash
pip install gunicorn eventlet
gunicorn -k eventlet -w 1 --bind 0.0.0.0:5000 run:app
```

### С Nginx

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }

    location /socket.io {
        proxy_pass http://127.0.0.1:5000/socket.io;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

### Docker

```dockerfile
FROM python:3.10-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 5000
CMD ["gunicorn", "-k", "eventlet", "-w", "1", "--bind", "0.0.0.0:5000", "run:app"]
```

```bash
docker build -t satellite-lifecycle .
docker run -p 5000:5000 satellite-lifecycle
```

## Проверка установки

После запуска откройте в браузере: `http://127.0.0.1:5000`

Войдите с тестовыми данными:
- Логин: `admin`
- Пароль: `admin123`

## Решение проблем

### Ошибка "Module not found"

```bash
pip install -r requirements.txt --force-reinstall
```

### Ошибка с базой данных

Удалите файл `satellite_lifecycle.db` и перезапустите приложение.

### Порт занят

Измените порт в `config.json` или остановите процесс на порту 5000.
