"""
Local development settings — overrides base.py
Never use these in production.
"""

from .base import *  # noqa

import environ
env = environ.Env()
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("DJANGO_SECRET_KEY", default="local-dev-secret-not-for-production")
DEBUG = True
ALLOWED_HOSTS = ["*"]

# Faster password hashing in tests
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# Show all SQL queries in dev (disable for performance testing)
# LOGGING = {
#     "version": 1,
#     "handlers": {"console": {"class": "logging.StreamHandler"}},
#     "loggers": {"django.db.backends": {"handlers": ["console"], "level": "DEBUG"}},
# }

CORS_ALLOW_ALL_ORIGINS = True

# Use console email backend locally
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# pgBouncer (Supabase transaction pooler) compatibility
DATABASES["default"]["CONN_MAX_AGE"] = 0
DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = True
