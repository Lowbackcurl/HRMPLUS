"""
Shared test fixtures for HRM+ AI agent tests.

Uses httpx.AsyncClient with TestClient for FastAPI endpoints.
All external calls (Anthropic API, Supabase) are mocked.
"""

import json
import os
import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient

os.environ.setdefault("ANTHROPIC_API_KEY", "test-key")
os.environ.setdefault("SUPABASE_URL", "https://test.supabase.co")
os.environ.setdefault("SUPABASE_SERVICE_ROLE_KEY", "test-service-key")

import main as _main_module  # noqa: E402

# AGENT_SECRET is computed at module load time from env. Patch it to a known test value
# so TestClient requests can pass the middleware regardless of what's in .env
TEST_AGENT_SECRET = "test-agent-secret"
_main_module.AGENT_SECRET = TEST_AGENT_SECRET

app = _main_module.app


@pytest.fixture(scope="session")
def client():
    """FastAPI test client with agent secret header."""
    with TestClient(app, headers={"X-Agent-Secret": TEST_AGENT_SECRET}) as c:
        yield c


# ─── Supabase mock factory ────────────────────────────────────────────────────

def make_supabase_mock():
    """Build a Supabase client mock with chainable query builder."""
    mock = MagicMock()

    def make_query_mock(data=None, error=None):
        q = MagicMock()
        result = MagicMock()
        result.data = data or []
        result.error = error
        q.execute.return_value = result
        # Chain methods return self so .select().eq().execute() works
        for method in ("select", "eq", "neq", "gte", "lte", "in_", "limit",
                       "order", "single", "ilike", "update", "insert", "upsert"):
            getattr(q, method).return_value = q
        return q

    mock._query_mock = make_query_mock
    return mock, make_query_mock


@pytest.fixture
def supabase_mock():
    mock, make_query = make_supabase_mock()
    return mock, make_query


# ─── Claude mock helpers ──────────────────────────────────────────────────────

def make_claude_text_response(text: str):
    """Simulate a Claude response with a text block (no tool use)."""
    block = MagicMock()
    block.type = "text"
    block.text = text
    response = MagicMock()
    response.stop_reason = "end_turn"
    response.content = [block]
    response.usage.input_tokens = 500
    response.usage.output_tokens = 200
    return response


def make_claude_tool_response(tool_name: str, tool_input: dict, tool_use_id: str = "tu_001"):
    """Simulate a Claude response that calls a tool."""
    block = MagicMock()
    block.type = "tool_use"
    block.name = tool_name
    block.input = tool_input
    block.id = tool_use_id
    response = MagicMock()
    response.stop_reason = "tool_use"
    response.content = [block]
    response.usage.input_tokens = 400
    response.usage.output_tokens = 100
    return response
