"""
Supabase client for the AI agent service.
All agents use this — never instantiate supabase directly.

Uses the SERVICE ROLE key — bypasses RLS.
This is intentional: agents act on behalf of the system, not a user.
Never expose this client or its key to the frontend.
"""

import os
from functools import lru_cache
from supabase import create_client, Client


@lru_cache(maxsize=1)
def get_supabase_client() -> Client:
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not key:
        raise RuntimeError("SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be set")
    return create_client(url, key)
