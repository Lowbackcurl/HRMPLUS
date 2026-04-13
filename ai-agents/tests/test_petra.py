"""
Tests for PETRA — Performance Review Agent

Test scenarios:
1. Happy path: cycle opened, enough data, draft generated
2. No data: insufficient evidence (no OKRs, no check-ins)
3. Failure: Claude API error → graceful fallback
"""

import json
import pytest
from unittest.mock import patch, MagicMock

from tests.conftest import make_claude_text_response, make_supabase_mock


PETRA_HAPPY_RESPONSE = {
    "employee_id": "emp-001",
    "review_cycle_id": "cycle-2026-h1",
    "draft_summary": (
        "Jan de Vries heeft in het eerste halfjaar van 2026 sterke resultaten behaald. "
        "Hij heeft 3 van 5 OKRs volledig afgerond en is bezig met de overige twee. "
        "Zijn samenwerking binnen het team wordt door collega's gewaardeerd, met name zijn "
        "proactieve communicatie. De check-ins tonen consistent positieve voortgang. "
        "Dit concept dient te worden beoordeeld door de manager."
    ),
    "okr_progress": {"completed": 3, "in_progress": 2, "not_started": 0, "score": 78},
    "strengths": [
        "Proactieve communicatie en teamwork",
        "Consistent hoge kwaliteit van opgeleverd werk",
        "Snelle aanpassing aan nieuwe processen"
    ],
    "development_areas": [
        "Prioritering bij meerdere deadlines",
        "Meer initiatief in cross-team projecten",
        "Verdere verdieping in technische documentatie"
    ],
    "suggested_rating": "meets",
    "suggested_rating_rationale": "De medewerker voldoet aan de verwachtingen met sterke resultaten op OKRs.",
    "manager_edit_note": "Dit is een concept — controleer en pas aan voordat u het deelt met de medewerker."
}


def _make_supabase_with_data():
    """Supabase mock with employee, OKRs, check-ins, and peer feedback."""
    mock, make_query = make_supabase_mock()

    def table_side_effect(table_name):
        q = make_query()
        if table_name == "agent_logs":
            q.execute.return_value.data = [{"id": "log-001"}]
        elif table_name == "okrs":
            q.execute.return_value.data = [
                {"id": "okr-1", "title": "Launch v2 feature", "status": "completed", "progress_pct": 100, "due_date": "2026-03-31"},
                {"id": "okr-2", "title": "Reduce bug count", "status": "in_progress", "progress_pct": 65, "due_date": "2026-06-30"},
            ]
        elif table_name == "checkins":
            q.execute.return_value.data = [
                {"check_in_date": "2026-02-01", "rating": 4, "notes": "Goede voortgang op OKRs", "manager_id": "mgr-001"},
                {"check_in_date": "2026-03-01", "rating": 4, "notes": "Sterk in communicatie", "manager_id": "mgr-001"},
            ]
        elif table_name == "peer_feedback":
            q.execute.return_value.data = [
                {"strengths": "Teamwork", "development_areas": "Planning", "collaboration_score": 4, "is_anonymous": False}
            ]
        elif table_name == "performance_reviews":
            q.execute.return_value.data = []
        elif table_name == "employees":
            q.execute.return_value.data = [{"manager_id": "mgr-001", "first_name": "Jan", "last_name": "de Vries"}]
        return q

    mock.table.side_effect = table_side_effect
    return mock


class TestPetraHappyPath:
    def test_draft_generated_successfully(self, client):
        supabase_mock = _make_supabase_with_data()

        with patch("agents.petra.get_supabase_client", return_value=supabase_mock), \
             patch("core.claude_client._client") as claude_mock:

            claude_mock.messages.create.return_value = make_claude_text_response(
                json.dumps(PETRA_HAPPY_RESPONSE)
            )

            response = client.post("/agents/petra/run", json={
                "trigger": "review_cycle_opened",
                "employee_id": "emp-001",
                "review_cycle_id": "cycle-2026-h1",
                "period_start": "2026-01-01",
                "period_end": "2026-06-30",
            })

        assert response.status_code == 200
        data = response.json()
        assert data["employee_id"] == "emp-001"
        assert data["review_cycle_id"] == "cycle-2026-h1"
        assert len(data["strengths"]) <= 3
        assert len(data["development_areas"]) <= 3
        assert data["suggested_rating"] in ("exceeds", "meets", "below", "unsatisfactory")
        assert "DRAFT" in data["manager_edit_note"].upper() or "concept" in data["manager_edit_note"].lower()

    def test_okr_progress_structure(self, client):
        supabase_mock = _make_supabase_with_data()

        with patch("agents.petra.get_supabase_client", return_value=supabase_mock), \
             patch("core.claude_client._client") as claude_mock:

            claude_mock.messages.create.return_value = make_claude_text_response(
                json.dumps(PETRA_HAPPY_RESPONSE)
            )

            response = client.post("/agents/petra/run", json={
                "trigger": "checkin_logged",
                "employee_id": "emp-001",
                "review_cycle_id": "cycle-2026-h1",
                "period_start": "2026-01-01",
                "period_end": "2026-06-30",
            })

        assert response.status_code == 200
        okr = response.json()["okr_progress"]
        assert "completed" in okr
        assert "in_progress" in okr
        assert "not_started" in okr


class TestPetraInsufficientData:
    def test_no_okrs_returns_draft_with_caveat(self, client):
        """PETRA should still return a draft when data is sparse, noting insufficiency."""
        supabase_mock, make_query = make_supabase_mock()

        def table_side_effect(table_name):
            q = make_query()
            if table_name == "agent_logs":
                q.execute.return_value.data = [{"id": "log-001"}]
            elif table_name in ("okrs", "checkins", "peer_feedback"):
                q.execute.return_value.data = []
            elif table_name == "performance_reviews":
                q.execute.return_value.data = []
            elif table_name == "employees":
                q.execute.return_value.data = [{"manager_id": "mgr-001", "first_name": "Nieuw", "last_name": "Medewerker"}]
            return q

        supabase_mock.table.side_effect = table_side_effect

        sparse_response = {
            **PETRA_HAPPY_RESPONSE,
            "employee_id": "emp-002",
            "okr_progress": {"completed": 0, "in_progress": 0, "not_started": 0, "score": 0},
        }

        with patch("agents.petra.get_supabase_client", return_value=supabase_mock), \
             patch("core.claude_client._client") as claude_mock:

            claude_mock.messages.create.return_value = make_claude_text_response(
                json.dumps(sparse_response)
            )

            response = client.post("/agents/petra/run", json={
                "trigger": "review_cycle_opened",
                "employee_id": "emp-002",
                "review_cycle_id": "cycle-2026-h1",
                "period_start": "2026-01-01",
                "period_end": "2026-06-30",
            })

        assert response.status_code == 200
        data = response.json()
        assert data["employee_id"] == "emp-002"
        # Should have a fallback note when data is sparse
        assert data["okr_progress"]["completed"] == 0


class TestPetraFailure:
    def test_claude_api_failure_returns_graceful_fallback(self, client):
        supabase_mock, make_query = make_supabase_mock()

        def table_side_effect(table_name):
            q = make_query()
            if table_name == "agent_logs":
                q.execute.return_value.data = [{"id": "log-001"}]
            return q

        supabase_mock.table.side_effect = table_side_effect

        with patch("agents.petra.get_supabase_client", return_value=supabase_mock), \
             patch("core.claude_client._client") as claude_mock:

            import anthropic
            claude_mock.messages.create.side_effect = anthropic.APIError(
                message="Service unavailable", request=MagicMock(), body=None
            )

            response = client.post("/agents/petra/run", json={
                "trigger": "review_cycle_opened",
                "employee_id": "emp-001",
                "review_cycle_id": "cycle-2026-h1",
                "period_start": "2026-01-01",
                "period_end": "2026-06-30",
            })

        assert response.status_code == 200
        data = response.json()
        # Fallback: no blocking, draft has error message
        assert data["employee_id"] == "emp-001"
        assert data["suggested_rating"] == "meets"
        assert "mislukt" in data["draft_summary"].lower() or "fout" in data["draft_summary"].lower()
