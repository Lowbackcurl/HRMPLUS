"""
shared/middleware.py
Re-exports SupabaseJWTMiddleware from authentication for Django MIDDLEWARE setting.
"""

from shared.authentication import SupabaseJWTMiddleware  # noqa: F401
