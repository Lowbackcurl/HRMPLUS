"""
Tests for PLEX — Planning & Scheduling Optimizer

Test scenarios:
1. Happy path: weekly cron run, gaps detected, draft assignments created
2. Leave approved trigger: gap employee triggers targeted coverage
3. Critical gap: coverage < 40%, alert_level = critical
4. Failure: Claude API error → graceful fallback
"""

import json
import pytest
from unittest.mock import patch, MagicMock

from tests.conftest import make_claude_text_response, make_supabase_mock


PLEX_HAPPY_RESPONSE = {
    "trigger": "weekly_planning_cron",
    "week_start": "2026-04-13",
    "department_coverage": {
        "Engineering": {"2026-04-14": 100, "2026-04-15": 85, "2026-04-16": 100},
        "Support": {"2026-04-14": 75, "2026-04-15": 50, "2026-04-16": 100},
    },
    "gaps": [
        {
            "department": "Support",
            "date": "2026-04-15",
            "required": 4,
            "available": 2,
            "severity": "warning"
        }
    ],
    "suggestions": [
        {
            "employee_id": "emp-005",
            "employee_name": "J. Bakker",
            "date": "2026-04-15",
            "rationale": "Beschikbaar verklaard, geen conflicten, < 40 uur deze week"
        }
    ],
    "draft_assignments": [],
    "manager_report": "## Weekplanning 13–19 april 2026\n\nEngineering: 95% bezetting. Support: let op dinsdag.",
    "alert_level": "warning"
}

PLEX_CRITICAL_RESPONSE = {
    **PLEX_HAPPY_RESPONSE,
    "gaps": [
        {
            "department": "Support",
            "date": "2026-04-15",
            "required": 5,
            "available": 1,
            "severity": "critical"
        }
    ],
    "alert_level": "critical",
    "department_coverage": {
        "Support": {"2026-04-15": 20}
    }
}


def _make_supabase():
    mock, make_query = make_supabase_mock()

    def table_side_effect(table_name):
        q = make_query()
        if table_name == "agent_logs":
            q.execute.return_value.data = [{"id": "log-001"}]
        elif table_name == "availability_slots":
            q.execute.return_value.data = [
                {"employee_id": "emp-001", "date": "2026-04-14", "start_time": "09:00", "end_time": "17:00", "slot_type": "available", "department_id": "dept-eng"},
                {"employee_id": "emp-005", "date": "2026-04-15", "start_time": "09:00", "end_time": "17:00", "slot_type": "available", "department_id": "dept-support"},
            ]
        elif table_name == "employees":
            q.execute.return_value.data = [
                {"id": "emp-001"}, {"id": "emp-002"}, {"id": "emp-005"}
            ]
        elif table_name == "leave_requests":
            q.execute.return_value.data = []
        elif table_name == "shift_templates":
            q.execute.return_value.data = [
                {"id": "st-001", "name": "Dagdienst", "department_id": "dept-eng", "day_of_week": 1, "start_time": "09:00", "end_time": "17:00", "min_staff_required": 3}
            ]
        elif table_name == "shift_assignments":
            q.execute.return_value.data = []
        return q

    mock.table.side_effect = table_side_effect
    return mock


class TestPlexWeeklyCron:
    def test_weekly_cron_produces_valid_result(self, client):
        supabase_mock = _make_supabase()

        with patch("agents.plex.get_supabase_client", return_value=supabase_mock), \
             patch("core.claude_client._client") as claude_mock:

            claude_mock.messages.create.return_value = make_claude_text_response(
                json.dumps(PLEX_HAPPY_RESPONSE)
            )

            response = client.post("/agents/plex/run", json={
                "trigger": "weekly_planning_cron",
                "week_start": "2026-04-13",
            })

        assert response.status_code == 200
        data = response.json()
        assert data["trigger"] == "weekly_planning_cron"
        assert data["alert_level"] in ("ok", "warning", "critical")
        assert isinstance(data["gaps"], list)
        assert isinstance(data["suggestions"], list)
        assert isinstance(data["draft_assignments"], list)
        assert len(data["manager_report"]) > 0

    def test_coverage_dict_structure(self, client):
        supabase_mock = _make_supabase()

        with patch("agents.plex.get_supabase_client", return_value=supabase_mock), \
             patch("core.claude_client._client") as claude_mock:

            claude_mock.messages.create.return_value = make_claude_text_response(
                json.dumps(PLEX_HAPPY_RESPONSE)
            )

            response = client.post("/agents/plex/run", json={
                "trigger": "weekly_planning_cron",
                "week_start": "2026-04-13",
            })

        data = response.json()
        coverage = data["department_coverage"]
        assert isinstance(coverage, dict)
        for dept, days in coverage.items():
            assert isinstance(dept, str)
            assert isinstance(days, dict)


class TestPlexLeaveApproved:
    def test_leave_approved_trigger(self, client):
        supabase_mock = _make_supabase()

        with patch("agents.plex.get_supabase_client", return_value=supabase_mock), \
             patch("core.claude_client._client") as claude_mock:

            leave_response = {
                **PLEX_HAPPY_RESPONSE,
                "trigger": "leave_approved",
                "week_start": "2026-04-21",
            }
            claude_mock.messages.create.return_value = make_claude_text_response(
                json.dumps(leave_response)
            )

            response = client.post("/agents/plex/run", json={
                "trigger": "leave_approved",
                "department_id": "dept-eng",
                "gap_employee_id": "emp-003",
                "gap_start": "2026-04-21",
                "gap_end": "2026-04-25",
            })

        assert response.status_code == 200
        data = response.json()
        assert data["trigger"] == "leave_approved"


class TestPlexCriticalGap:
    def test_critical_coverage_sets_alert_level(self, client):
        supabase_mock = _make_supabase()

        with patch("agents.plex.get_supabase_client", return_value=supabase_mock), \
             patch("core.claude_client._client") as claude_mock:

            claude_mock.messages.create.return_value = make_claude_text_response(
                json.dumps(PLEX_CRITICAL_RESPONSE)
            )

            response = client.post("/agents/plex/run", json={
                "trigger": "weekly_planning_cron",
                "week_start": "2026-04-13",
            })

        assert response.status_code == 200
        data = response.json()
        assert data["alert_level"] == "critical"
        assert any(g["severity"] == "critical" for g in data["gaps"])

    def test_critical_gap_gap_structure(self, client):
        supabase_mock = _make_supabase()

        with patch("agents.plex.get_supabase_client", return_value=supabase_mock), \
             patch("core.claude_client._client") as claude_mock:

            claude_mock.messages.create.return_value = make_claude_text_response(
                json.dumps(PLEX_CRITICAL_RESPONSE)
            )

            response = client.post("/agents/plex/run", json={
                "trigger": "weekly_planning_cron",
                "week_start": "2026-04-13",
            })

        gaps = response.json()["gaps"]
        for gap in gaps:
            assert "department" in gap
            assert "date" in gap
            assert "required" in gap
            assert "available" in gap
            assert gap["severity"] in ("warning", "critical")


class TestPlexFailure:
    def test_api_failure_returns_graceful_fallback(self, client):
        supabase_mock = _make_supabase()

        with patch("agents.plex.get_supabase_client", return_value=supabase_mock), \
             patch("core.claude_client._client") as claude_mock:

            import anthropic
            claude_mock.messages.create.side_effect = anthropic.APIError(
                message="Timeout", request=MagicMock(), body=None
            )

            response = client.post("/agents/plex/run", json={
                "trigger": "weekly_planning_cron",
                "week_start": "2026-04-13",
            })

        assert response.status_code == 200
        data = response.json()
        assert data["alert_level"] == "warning"
        assert "PLEX" in data["manager_report"] or "fout" in data["manager_report"].lower()
        assert data["gaps"] == []
        assert data["draft_assignments"] == []
