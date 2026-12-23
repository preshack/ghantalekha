import os
from dotenv import load_dotenv

load_dotenv()

# Placeholder values that are safe only for local development.
_DEV_SECRET_KEY = 'dev-secret-key-change-in-production'
_INSECURE_SECRET_KEYS = {
    _DEV_SECRET_KEY,
    'change-me-to-a-random-secret-key-at-least-32-chars',
}


def _is_production_env():
    env = (os.environ.get('FLASK_ENV') or os.environ.get('APP_ENV') or '').strip().lower()
    return env == 'production'


def _secret_key_error():
    return RuntimeError(
        'SECRET_KEY must be set to a strong random value (32+ chars) '
        'when FLASK_ENV/APP_ENV=production or ProductionConfig is used. '
        'Generate one with: python -c "import secrets; print(secrets.token_hex(32))"'
    )


def _load_secret_key():
    """Read SECRET_KEY from the environment.

    In production a real key is mandatory: a missing or known placeholder value
    raises immediately so the app never starts with a publicly known key.
    In development/testing we fall back to a clearly-marked insecure value so
    local setup works without extra configuration.
    """
    key = os.environ.get('SECRET_KEY')
    if _is_production_env():
        if not key or not key.strip() or key in _INSECURE_SECRET_KEYS:
            raise _secret_key_error()
        return key
    if key:
        return key
    # Clearly marked, insecure development fallback only.
    return _DEV_SECRET_KEY


class Config:
    """Base configuration."""
    SECRET_KEY = _load_secret_key()
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL', 'postgresql://workclock:workclock_password@localhost:5432/workclock')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_size': 10,
        'pool_recycle': 1800,
        'pool_pre_ping': True,
    }

    # Session
    SESSION_TYPE = 'redis'
    SESSION_PERMANENT = False
    SESSION_KEY_PREFIX = 'workclock:'
    SESSION_REDIS = None  # Set in create_app from REDIS_URL

    # CSRF
    WTF_CSRF_ENABLED = True

    # Rate limiting
    # Use memory storage if no Redis URL provides (or if it's localhost in production)
    _redis_url = os.environ.get('RATELIMIT_STORAGE_URI') or os.environ.get('REDIS_URL')
    if _redis_url and 'localhost' not in _redis_url:
        RATELIMIT_STORAGE_URI = _redis_url
    else:
        RATELIMIT_STORAGE_URI = 'memory://'
    
    RATELIMIT_DEFAULT = '200/hour'

    # Mail
    MAIL_SERVER = os.environ.get('SMTP_HOST', 'smtp.gmail.com')
    MAIL_PORT = int(os.environ.get('SMTP_PORT', 587))
    MAIL_USE_TLS = True
    MAIL_USE_SSL = False
    MAIL_USERNAME = os.environ.get('SMTP_USER', '')
    MAIL_PASSWORD = os.environ.get('SMTP_PASS', '')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER', 'noreply@workclock.com')

    # Manager email fallback
    MANAGER_EMAIL = os.environ.get('MANAGER_EMAIL', 'manager@workclock.com')

    # Seed manager password override (local/evaluation seeding only)
    SEED_MANAGER_PASSWORD = os.environ.get('SEED_MANAGER_PASSWORD', '')

    # Business rules
    OVERTIME_MONTHLY_THRESHOLD = int(os.environ.get('OVERTIME_MONTHLY_THRESHOLD', 160))

    # Redis
    REDIS_URL = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')

    # Scheduler
    SCHEDULER_API_ENABLED = False


class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = True
    SESSION_TYPE = 'filesystem'


class ProductionConfig(Config):
    """Production configuration."""
    DEBUG = False
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'

    @classmethod
    def validate(cls):
        """Fail fast if production is started without a real secret key."""
        if not cls.SECRET_KEY or cls.SECRET_KEY in _INSECURE_SECRET_KEYS:
            raise _secret_key_error()


class TestingConfig(Config):
    """Testing configuration."""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False
    SESSION_TYPE = 'filesystem'


config_by_name = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig,
}
