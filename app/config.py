import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(BASE_DIR, 'config.json')


def load_config():
    with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)


def get_database_uri(config):
    db_config = config.get('database', {})
    db_type = db_config.get('type', 'sqlite')
    
    if db_type == 'sqlite':
        db_path = db_config.get('sqlite', {}).get('path', 'satellite_lifecycle.db')
        return f'sqlite:///{os.path.join(BASE_DIR, db_path)}'
    elif db_type == 'postgresql':
        pg = db_config.get('postgresql', {})
        return f"postgresql://{pg.get('username')}:{pg.get('password')}@{pg.get('host')}:{pg.get('port')}/{pg.get('database')}"
    
    return 'sqlite:///satellite_lifecycle.db'


class Config:
    _config = None
    
    @classmethod
    def _load(cls):
        if cls._config is None:
            cls._config = load_config()
        return cls._config
    
    @property
    def SECRET_KEY(self):
        return self._load().get('secret_key', 'dev-secret-key')
    
    @property
    def SQLALCHEMY_DATABASE_URI(self):
        return get_database_uri(self._load())
    
    @property
    def SQLALCHEMY_TRACK_MODIFICATIONS(self):
        return False
    
    @property
    def SERVER_HOST(self):
        return self._load().get('server', {}).get('host', '127.0.0.1')
    
    @property
    def SERVER_PORT(self):
        return self._load().get('server', {}).get('port', 5000)
    
    @property
    def DEBUG(self):
        return self._load().get('server', {}).get('debug', False)


config = Config()
