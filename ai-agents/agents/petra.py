"""
PETRA — Performance Review Agent
Endpoint: POST /agents/petra/run
Triggered by: apps.performance.tasks.on_review_cycle_opened / on_checkin_logged

PETRA drafts, never finalises. Manager must review before sharing with employee.
"""

import logging
from datetime import date
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from core.claude_client import run_agent, hash_payload
from core.supabase_client import get_supabase_client

logger = logging.getLogger(__name__)
router = APIRouter()


# ─── Schemas ─────────────────────────────────────────────────────────────────

class PetraPayload(BaseModel):
    trigger: Literal["review_cycle_opened", "checkin_logged"]
    employee_id: str
    review_cycle_id: str
    period_start: str   # ISO date
    period_end: str     # ISO date


class PetraResult(BaseModel):
    employee_id: str
    review_cycle_id: str
    draft_summary: str              # 400-word Dutch performance summary
    okr_progress: dict              # {completed, in_progress, not_started, score}
    strengths: list[str]            # max 3
    development_areas: list[str]    # max 3
    suggested_rating: str           # exceeds / meets / below / unsatisfactory
    suggested_rating_rationale: str
    manager_edit_note: str


# ─── Tools ───────────────────────────────────────────────────────────────────

PETRA_TOOLS = [
    {
        "name": "get_employee_okrs",
        "description": "Fetch all OKRs for the employee during the review period with their status and progress.",
        "input_schema": {
            "type": "object",
            "required": ["employee_id", "period_start", "period_end"],
            "properties": {
                "employee_id": {"type": "string"},
                "period_start": {"type": "string"},
                "period_end": {"type": "string"}
            }
        }
    },
    {
        "name": "get_checkin_notes",
        "description": "Retrieve all manager check-in notes for the employee during the review period.",
        "input_schema": {
            "type": "object",
            "required": ["employee_id", "period_start", "period_end"],
            "properties": {
                "employee_id": {"type": "string"},
                "period_start": {"type": "string"},
                "period_end": {"type": "string"}
            }
        }
    },
    {
        "name": "get_peer_feedback",
        "description": "Retrieve 360-degree peer feedback for the employee in the review cycle.",
        "input_schema": {
            "type": "object",
            "required": ["employee_id", "review_cycle_id"],
            "properties": {
                "employee_id": {"type": "string"},
                "review_cycle_id": {"type": "string"}
            }
        }
    },
    {
        "name": "get_previous_review",
        "description": "Fetch the previous cycle's finalised review for continuity and tracking development areas.",
        "input_schema": {
            "type": "object",
            "required": ["employee_id"],
            "properties": {
                "employee_id": {"type": "string"}
            }
        }
    },
    {
        "name": "write_draft_review",
        "description": "Save PETRA's draft to the performance_reviews table with status=draft.",
        "input_schema": {
            "type": "object",
            "required": ["employee_id", "review_cycle_id", "draft_data"],
            "properties": {
                "employee_id": {"type": "string"},
                "review_cycle_id": {"type": "string"},
                "draft_data": {"type": "object"}
            }
        }
    },
    {
        "name": "notify_manager",
        "description": "Alert the employee's manager that a PETRA draft is ready for review.",
        "input_schema": {
            "type": "object",
            "required": ["employee_id", "review_cycle_id"],
            "properties": {
                "employee_id": {"type": "string"},
                "review_cycle_id": {"type": "string"}
            }
        }
    }
]


# ─── Tool handler ─────────────────────────────────────────────────────────────

def make_tool_handler(payload: PetraPayload):
    supabase = get_supabase_client()

    def handle_tool(tool_name: str, tool_input: dict) -> dict:

        if tool_name == "get_employee_okrs":
            result = supabase.table("okrs").select(
                "id, title, description, status, progress_pct, due_date"
            ).eq("employee_id", tool_input["employee_id"]).gte(
                "due_date", tool_input["period_start"]
            ).lte("due_date", tool_input["period_end"]).execute()

            okrs = result.data or []
            completed = [o for o in okrs if o["status"] == "completed"]
            in_progress = [o for o in okrs if o["status"] == "in_progress"]
            not_started = [o for o in okrs if o["status"] == "not_started"]
            avg_progress = (
                sum(o["progress_pct"] for o in okrs) / len(okrs) if okrs else 0
            )
            return {
                "okrs": okrs,
                "summary": {
                    "total": len(okrs),
                    "completed": len(completed),
                    "in_progress": len(in_progress),
                    "not_started": len(not_started),
                    "avg_progress_pct": round(avg_progress, 1),
                }
            }

        elif tool_name == "get_checkin_notes":
            result = supabase.table("checkins").select(
                "check_in_date, rating, notes, manager_id"
            ).eq("employee_id", tool_input["employee_id"]).gte(
                "check_in_date", tool_input["period_start"]
            ).lte("check_in_date", tool_input["period_end"]).order(
                "check_in_date"
            ).execute()
            return {"checkins": result.data or [], "count": len(result.data or [])}

        elif tool_name == "get_peer_feedback":
            result = supabase.table("peer_feedback").select(
                "strengths, development_areas, collaboration_score, is_anonymous"
            ).eq("subject_id", tool_input["employee_id"]).eq(
                "review_cycle_id", tool_input["review_cycle_id"]
            ).execute()
            feedback = result.data or []
            # Redact reviewer identity from anonymous entries
            for fb in feedback:
                if fb.get("is_anonymous"):
                    fb.pop("reviewer_id", None)
            return {"feedback": feedback, "count": len(feedback)}

        elif tool_name == "get_previous_review":
            result = supabase.table("performance_reviews").select(
                "draft_summary, final_rating, petra_strengths, petra_improvements, finalised_at"
            ).eq("employee_id", tool_input["employee_id"]).eq(
                "status", "finalised"
            ).order("finalised_at", desc=True).limit(1).execute()

            if result.data:
                return result.data[0]
            return {"note": "No previous finalised review found — this is the first cycle."}

        elif tool_name == "write_draft_review":
            draft = tool_input["draft_data"]
            # Find existing review record or create
            existing = supabase.table("performance_reviews").select("id").eq(
                "employee_id", tool_input["employee_id"]
            ).eq("review_cycle_id", tool_input["review_cycle_id"]).execute()

            update_data = {
                "status": "draft",
                "draft_summary": draft.get("draft_summary", ""),
                "petra_strengths": draft.get("strengths", []),
                "petra_improvements": draft.get("development_areas", []),
                "petra_suggested_rating": draft.get("suggested_rating", ""),
            }

            if existing.data:
                supabase.table("performance_reviews").update(update_data).eq(
                    "id", existing.data[0]["id"]
                ).execute()
                return {"updated": True, "review_id": existing.data[0]["id"]}
            else:
                update_data["employee_id"] = tool_input["employee_id"]
                update_data["review_cycle_id"] = tool_input["review_cycle_id"]
                created = supabase.table("performance_reviews").insert(update_data).execute()
                return {"created": True, "review_id": created.data[0]["id"] if created.data else None}

        elif tool_name == "notify_manager":
            # Find the employee's manager
            emp = supabase.table("employees").select("manager_id, first_name, last_name").eq(
                "id", tool_input["employee_id"]
            ).single().execute()
            manager_id = emp.data.get("manager_id") if emp.data else None
            employee_name = f"{emp.data.get('first_name', '')} {emp.data.get('last_name', '')}".strip() if emp.data else "onbekend"
            logger.info(
                f"[PETRA] Notify manager {manager_id}: draft ready for {employee_name} "
                f"(cycle {tool_input['review_cycle_id']})"
            )
            return {"notified": True, "manager_id": manager_id}

        return {"error": f"Unknown tool: {tool_name}"}

    return handle_tool


# ─── Main endpoint ────────────────────────────────────────────────────────────

@router.post("/run", response_model=PetraResult)
async def run_petra(payload: PetraPayload):
    supabase = get_supabase_client()
    input_hash = hash_payload(payload.dict())

    log_entry = supabase.table("agent_logs").insert({
        "agent_id": "petra",
        "trigger": payload.trigger,
        "employee_id": payload.employee_id,
        "input_hash": input_hash,
        "status": "running",
    }).execute()
    log_id = log_entry.data[0]["id"]

    try:
        messages = [{
            "role": "user",
            "content": (
                f"Draft a performance review for employee {payload.employee_id}. "
                f"Review cycle ID: {payload.review_cycle_id}. "
                f"Period: {payload.period_start} to {payload.period_end}. "
                f"Trigger: {payload.trigger}. "
                "Use get_employee_okrs, get_checkin_notes, get_peer_feedback, and get_previous_review "
                "to gather all available evidence. Then write_draft_review and notify_manager. "
                "Return your complete draft as JSON."
            )
        }]

        result = run_agent(
            agent_id="petra",
            messages=messages,
            tools=PETRA_TOOLS,
            tool_handler=make_tool_handler(payload),
            max_tokens=2048,
        )

        if result["status"] == "failed":
            raise RuntimeError(result.get("error", "Agent failed"))

        parsed = result["parsed"]
        if not parsed:
            raise ValueError("PETRA returned non-JSON response")

        supabase.table("agent_logs").update({
            "status": "completed",
            "result_summary": f"rating={parsed.get('suggested_rating')} strengths={len(parsed.get('strengths', []))}",
            "tokens_used": result["tokens_used"],
            "duration_ms": result["duration_ms"],
        }).eq("id", log_id).execute()

        return PetraResult(**parsed)

    except Exception as e:
        logger.error(f"[PETRA] Failed for employee {payload.employee_id}: {e}")
        supabase.table("agent_logs").update({
            "status": "failed", "error_message": str(e)
        }).eq("id", log_id).execute()

        return PetraResult(
            employee_id=payload.employee_id,
            review_cycle_id=payload.review_cycle_id,
            draft_summary=(
                "PETRA kon geen concept genereren door een technische fout. "
                "Schrijf de beoordeling handmatig op basis van de beschikbare gegevens."
            ),
            okr_progress={"completed": 0, "in_progress": 0, "not_started": 0, "score": 0},
            strengths=["Kon niet worden bepaald — handmatige invoer vereist"],
            development_areas=["Kon niet worden bepaald — handmatige invoer vereist"],
            suggested_rating="meets",
            suggested_rating_rationale="PETRA-analyse mislukt — manager dient zelf een oordeel te vellen.",
            manager_edit_note=(
                "Dit is een fallback concept. PETRA heeft de analyse niet kunnen voltooien. "
                "Controleer en pas volledig aan voordat u het deelt met de medewerker."
            ),
        )
