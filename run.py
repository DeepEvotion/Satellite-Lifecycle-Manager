from app import create_app, socketio
from app.config import config
from app.scheduler import start_scheduler, stop_scheduler
import atexit

app = create_app()

# Запустить планировщик задач с app context
start_scheduler(app)

# Остановить планировщик при выходе
atexit.register(stop_scheduler)

if __name__ == '__main__':
    # Используем socketio.run вместо app.run для поддержки WebSockets
    socketio.run(app, host=config.SERVER_HOST, port=config.SERVER_PORT, debug=config.DEBUG)
