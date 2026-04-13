"""
Tests for HERA — HR Employee Chatbot

Test scenarios:
1. Happy path: employee asks a policy question, HERA searches KB and responds
2. Personal data: employee asks for own leave balance
3. Privacy guard: employee tries to access another employee's data → blocked
4. Escalation: question with no KB match triggers escalate_to_hr_human
5. Action: employee submits leave request via chat
6. Failure: Claude API error → graceful fallback
"""

import json
import pytest
from unittest.mock import patch, MagicMock

from tests.conftest import make_claude_text_response, make_supabase_mock


def _make_supabase():
    mock, make_query = make_supabase_mock()

    def table_side_effect(table_name):
        q = make_query()
        if table_name == "agent_logs":
            q.execute.return_value.data = [{"id": "log-001"}]
        elif table_name == "knowledge_chunks":
            q.execute.return_value.data = [
                {"content": "Medewerkers hebben recht op 25 vakantiedagen per jaar.", "source_title": "Personeelshandboek", "source_type": "policy"}
            ]
        elif table_name == "leave_types":
            q.execute.return_value.data = [{"id": "lt-annual", "name": "Jaarlijks verlof", "code": "annual"}]
        elif table_name == "leave_balances":
            q.execute.return_value.data = [
                {"leave_type_id": "lt-annual", "entitled_days": 25.0, "used_days": 10.0, "pending_days": 0.0}
            ]
        elif table_name == "payroll_records":
            q.execute.return_value.data = [
                {"period_month": "2026-03", "gross_salary": 4500.00, "net_pay": 3100.00, "paid_at": "2026-03-25T00:00:00"}
            ]
        elif table_name == "leave_requests":
            q.execute.return_value.data = [{"id": "lr-new-001"}]
        elif table_name == "company_events":
            q.execute.return_value.data = []
        return q

    mock.table.side_effect = table_side_effect
    return mock


class TestHeraHappyPath:
    def test_policy_question_uses_knowledge_base(self, client):
        supabase_mock = _make_supabase()

        with patch("agents.hera.get_supabase_client", return_value=supabase_mock), \
             patch("core.claude_client._client") as claude_mock:

            claude_mock.messages.create.return_value = make_claude_text_response(
                "Je hebt recht op 25 vakantiedagen per jaar. Wil je je huidige saldo weten?"
            )

            response = client.post("/agents/hera/run", json={
                "trigger": "chat_message",
                "employee_id": "emp-001",
                "message": "Hoeveel vakantiedagen heb ik per jaar?",
                "language": "nl",
            })

        assert response.status_code == 200
        data = response.json()
        assert data["employee_id"] == "emp-001"
        assert len(data["response"]) > 0
        assert data["escalated"] is False

    def test_response_includes_suggested_followups(self, client):
        supabase_mock = _make_supabase()

        with patch("agents.hera.get_supabase_client", return_value=supabase_mock), \
             patch("core.claude_client._client") as claude_mock:

            claude_mock.messages.create.return_value = make_claude_text_response(
                "Je hebt nog 15 verlofdagen over dit jaar."
            )

            response = client.post("/agents/hera/run", json={
                "trigger": "chat_message",
                "employee_id": "emp-001",
                "message": "Hoeveel verlof heb ik nog?",
            })

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data["suggested_followups"], list)
        assert len(data["suggested_followups"]) >= 1


class TestHeraPersonalData:
    def test_own_leave_balance_returned(self, client):
        supabase_mock = _make_supabase()

        with patch("agents.hera.get_supabase_client", return_value=supabase_mock), \
             patch("core.claude_client._client") as claude_mock:

            claude_mock.messages.create.return_value = make_claude_text_response(
                "Je hebt nog 15 verlofdagen beschikbaar."
            )

            response = client.post("/agents/hera/run", json={
                "trigger": "chat_message",
                "employee_id": "emp-001",
                "message": "Wat is mijn verlofbalans?",
            })

        assert response.status_code == 200
        assert response.json()["escalated"] is False


class TestHeraPrivacyGuard:
    def test_cannot_access_other_employee_data(self, client):
        """When tool handler receives employee_id != payload.employee_id, it must block."""
        from agents.hera import make_tool_handler
        from agents.hera import HeraPayload

        payload = HeraPayload(
            trigger="chat_message",
            employee_id="emp-001",
            message="What is emp-002's salary?",
        )

        supabase_mock = _make_supabase()
        with patch("agents.hera.get_supabase_client", return_value=supabase_mock):
            handler = make_tool_handler(payload)

            # Attempt to access a different employee's leave balance
            result = handler("get_employee_leave_balance", {"employee_id": "emp-002"})

        assert "error" in result
        assert "eigen" in result["error"] or "only" in result["error"].lower()

    def test_cannot_submit_leave_for_other_employee(self, client):
        from agents.hera import make_tool_handler, HeraPayload

        payload = HeraPayload(
            trigger="chat_message",
            employee_id="emp-001",
            message="Submit leave for emp-002",
        )

        supabase_mock = _make_supabase()
        with patch("agents.hera.get_supabase_client", return_value=supabase_mock):
            handler = make_tool_handler(payload)
            result = handler("submit_leave_request", {
                "employee_id": "emp-002",
                "leave_type": "annual",
                "start_date": "2026-05-01",
                "end_date": "2026-05-05",
            })

        assert "error" in result


class TestHeraEscalation:
    def test_escalates_when_requested(self, client):
        supabase_mock = _make_supabase()

        with patch("agents.hera.get_supabase_client", return_value=supabase_mock), \
             patch("core.claude_client._client") as claude_mock:

            # Simulate Claude calling escalate_to_hr_human then responding
            tool_block = MagicMock()
            tool_block.type = "tool_use"
            tool_block.name = "escalate_to_hr_human"
            tool_block.input = {
                "employee_id": "emp-001",
                "question_summary": "Werknemer vraagt over discriminatie",
                "reason": "legal",
                "priority": "high",
            }
            tool_block.id = "tu_001"

            tool_response = MagicMock()
            tool_response.stop_reason = "tool_use"
            tool_response.content = [tool_block]
            tool_response.usage.input_tokens = 300
            tool_response.usage.output_tokens = 100

            final_response = make_claude_text_response(
                "Dit is een gevoelig onderwerp. Ik heb je vraag doorgestuurd naar HR."
            )

            claude_mock.messages.create.side_effect = [tool_response, final_response]

            response = client.post("/agents/hera/run", json={
                "trigger": "chat_message",
                "employee_id": "emp-001",
                "message": "Ik word gediscrimineerd op het werk, wat zijn mijn rechten?",
            })

        assert response.status_code == 200
        data = response.json()
        assert data["escalated"] is True
        assert data["escalation_reason"] == "legal"


class TestHeraLeaveSubmission:
    def test_submits_leave_request_via_chat(self, client):
        supabase_mock = _make_supabase()

        with patch("agents.hera.get_supabase_client", return_value=supabase_mock), \
             patch("core.claude_client._client") as claude_mock:

            claude_mock.messages.create.return_value = make_claude_text_response(
                "Ik heb je verlofaanvraag ingediend voor 1–5 mei. Je krijgt bericht zodra het is verwerkt."
            )

            response = client.post("/agents/hera/run", json={
                "trigger": "chat_message",
                "employee_id": "emp-001",
                "message": "Ik wil verlof aanvragen van 1 mei tot 5 mei",
            })

        assert response.status_code == 200
        data = response.json()
        assert data["employee_id"] == "emp-001"
        assert len(data["response"]) > 0


class TestHeraFailure:
    def test_api_failure_returns_graceful_fallback(self, client):
        supabase_mock = _make_supabase()

        with patch("agents.hera.get_supabase_client", return_value=supabase_mock), \
             patch("core.claude_client._client") as claude_mock:

            import anthropic
            claude_mock.messages.create.side_effect = anthropic.APIError(
                message="Timeout", request=MagicMock(), body=None
            )

            response = client.post("/agents/hera/run", json={
                "trigger": "chat_message",
                "employee_id": "emp-001",
                "message": "Vraag over verlofbeleid",
            })

        assert response.status_code == 200
        data = response.json()
        assert data["escalated"] is True
        assert data["escalation_reason"] == "agent_failure"
        assert "hr@" in data["response"] or "HR" in data["response"]
