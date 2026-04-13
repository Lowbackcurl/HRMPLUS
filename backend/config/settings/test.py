"""
Test settings — used by pytest only.
Uses SQLite for speed and isolation (no Supabase connection needed for unit/integration tests).
"""

from .base import *  # noqa

SECRET_KEY = "test-secret-key-not-for-production"
DEBUG = True
ALLOWED_HOSTS = ["*"]

# SQLite — fast, no external DB needed for tests
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

# Faster password hashing
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

CORS_ALLOW_ALL_ORIGINS = True
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# Stub external service vars so settings don't crash on import
SUPABASE_URL = "https://test.supabase.co"
SUPABASE_ANON_KEY = "test-anon-key"
SUPABASE_SERVICE_ROLE_KEY = "test-service-role-key"
SUPABASE_JWT_SECRET = "test-jwt-secret-32-chars-minimum!!"
ANTHROPIC_API_KEY = "test-anthropic-key"
RESEND_API_KEY = "test-resend-key"
REDIS_URL = "redis://localhost:6379/1"
CELERY_TASK_ALWAYS_EAGER = True  # Run Celery tasks synchronously in tests
