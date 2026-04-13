"""
Supabase JWT Authentication for Django REST Framework.

Supabase Auth issues JWTs signed with the project's JWT secret.
This backend verifies those tokens and maps them to Django Employee records.

Flow:
  1. User logs in via Supabase Auth (Google/Microsoft OAuth or magic link)
  2. Frontend receives a Supabase JWT
  3. Frontend sends JWT in Authorization: Bearer <token> header
  4. This backend verifies the JWT and loads the matching Employee
"""

import jwt
import logging
from django.conf import settings
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

logger = logging.getLogger(__name__)


class SupabaseJWTAuthentication(BaseAuthentication):
    """
    Verifies Supabase JWTs and returns the matching Employee instance.
    The Employee must have supabase_uid matching the JWT 'sub' claim.
    """

    def authenticate(self, request):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return None

        token = auth_header.split(" ", 1)[1].strip()
        if not token:
            return None

        try:
            payload = jwt.decode(
                token,
                settings.SUPABASE_JWT_SECRET,  # Add to settings: env("SUPABASE_JWT_SECRET")
                algorithms=["HS256"],
                options={"verify_exp": True},
                audience="authenticated",
            )
        except jwt.ExpiredSignatureError:
            raise AuthenticationFailed("Token has expired.")
        except jwt.InvalidTokenError as e:
            raise AuthenticationFailed(f"Invalid token: {e}")

        supabase_uid = payload.get("sub")
        if not supabase_uid:
            raise AuthenticationFailed("Token missing 'sub' claim.")

        try:
            from apps.employees.models import Employee
            employee = Employee.objects.select_related("department", "manager").get(
                supabase_uid=supabase_uid
            )
        except Employee.DoesNotExist:
            raise AuthenticationFailed(
                "No employee found for this account. Contact HR to set up your account."
            )

        if not employee.is_active or employee.is_deleted:
            raise AuthenticationFailed("Your account is inactive. Contact HR.")

        return (employee, token)

    def authenticate_header(self, request):
        return "Bearer"


class SupabaseJWTMiddleware:
    """
    Optional middleware version — attaches user to request without raising.
    Useful for public endpoints that optionally show personalised content.
    """
    def __init__(self, get_response):
        self.get_response = get_response
        self.auth = SupabaseJWTAuthentication()

    def __call__(self, request):
        try:
            result = self.auth.authenticate(request)
            if result:
                request.user, request.auth = result
        except AuthenticationFailed:
            pass
        return self.get_response(request)
