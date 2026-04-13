"""
LENA — Leave & Absence Agent
Endpoint: POST /agents/lena/run
Triggered by: apps.leave.tasks.on_leave_request_submitted
"""

import logging
from datetime import date, datetime, timedelta
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from core.claude_client import run_agent, hash_payload
from core.supabase_client import get_supabase_client

logger = logging.getLogger(__name__)
router = APIRouter()


# ─── Schemas ─────────────────────────────────────────────────────────────────

class LenaPayload(BaseModel):
    trigger: Literal["leave_request_submitted", "leave_conflict_check"]
    request_id: str
    employee_id: str
    leave_type: str
    start_date: str   # ISO date
    end_date: str
    days_requested: float
    employee_note: str | None = None


class LenaResult(BaseModel):
    request_id: str
    recommendation: Literal["auto_approve", "escalate", "reject"]
    auto_approved: bool
    reason: str
    team_coverage_status: Literal["ok", "tight", "critical"]
    conflicts: list[str]
    manager_briefing: str
    employee_message: str


# ─── Tools ───────────────────────────────────────────────────────────────────

LENA_TOOLS = [
    {
        "name": "get_employee_leave_balance",
        "description": "Get the remaining leave balance for an employee by leave type and year.",
        "input_schema": {
            "type": "object",
            "required": ["employee_id", "leave_type_code"],
            "properties": {
                "employee_id": {"type": "string"},
                "leave_type_code": {"type": "string"},
                "year": {"type": "integer"}
            }
        }
    },
    {
        "name": "get_team_leave_calendar",
        "description": "Get all approved leave requests overlapping a date range for the employee's team.",
        "input_schema": {
            "type": "object",
            "required": ["employee_id", "start_date", "end_date"],
            "properties": {
                "employee_id": {"type": "string"},
                "start_date": {"type": "string"},
                "end_date": {"type": "string"}
            }
        }
    },
    {
        "name": "get_leave_policy",
        "description": "Get the leave policy for a given leave type, including min notice days, blackout periods, and auto-approve threshold.",
        "input_schema": {
            "type": "object",
            "required": ["leave_type_code"],
            "properties": {
                "leave_type_code": {"type": "string"},
                "department_id": {"type": "string"}
            }
        }
    },
    {
        "name": "update_leave_request_status",
        "description": "Write LENA's decision back to the leave request record.",
        "input_schema": {
            "type": "object",
            "required": ["request_id", "recommendation", "auto_approved"],
            "properties": {
                "request_id": {"type": "string"},
                "recommendation": {"type": "string"},
                "auto_approved": {"type": "boolean"},
                "lena_result": {"type": "object"}
            }
        }
    },
    {
        "name": "notify_employee",
        "description": "Send a notification to the employee about their leave request status.",
        "input_schema": {
            "type": "object",
            "required": ["employee_id", "message", "notification_type"],
            "properties": {
                "employee_id": {"type": "string"},
                "message": {"type": "string"},
                "notification_type": {"type": "string", "enum": ["approved", "rejected", "info"]}
            }
        }
    },
    {
        "name": "notify_manager",
        "description": "Send an escalation notification to the employee's manager.",
        "input_schema": {
            "type": "object",
            "required": ["employee_id", "briefing"],
            "properties": {
                "employee_id": {"type": "string"},
                "briefing": {"type": "string"}
            }
        }
    }
]


# ─── Tool handler ─────────────────────────────────────────────────────────────

def make_tool_handler(payload: LenaPayload):
    supabase = get_supabase_client()

    def handle_tool(tool_name: str, tool_input: dict) -> dict:

        if tool_name == "get_employee_leave_balance":
            year = tool_input.get("year", date.today().year)
            # Get leave type ID first
            lt = supabase.table("leave_types").select("id").eq(
                "code", tool_input["leave_type_code"]
            ).execute()
            if not lt.data:
                return {"error": "Leave type not found", "remaining_days": 0}
            lt_id = lt.data[0]["id"]

            bal = supabase.table("leave_balances").select("*").eq(
                "employee_id", tool_input["employee_id"]
            ).eq("leave_type_id", lt_id).eq("year", year).execute()

            if bal.data:
                b = bal.data[0]
                remaining = float(b["entitled_days"]) - float(b["used_days"]) - float(b["pending_days"])
                return {**b, "remaining_days": remaining}
            return {"remaining_days": 25.0, "note": "No balance record — using default entitlement"}

        elif tool_name == "get_team_leave_calendar":
            # Find employee's manager and team
            emp = supabase.table("employees").select("manager_id, department_id").eq(
                "id", tool_input["employee_id"]
            ).single().execute()
            if not emp.data:
                return {"conflicts": [], "team_size": 0, "coverage_pct": 100}

            manager_id = emp.data.get("manager_id")
            dept_id = emp.data.get("department_id")

            # Count team size
            team = supabase.table("employees").select("id, first_name, last_name").eq(
                "manager_id", manager_id
            ).eq("status", "active").execute() if manager_id else supabase.table("employees").select(
                "id, first_name, last_name"
            ).eq("department_id", dept_id).eq("status", "active").execute()

            team_ids = [m["id"] for m in (team.data or [])]
            team_size = len(team_ids)

            # Find overlapping approved leave
            overlapping = supabase.table("leave_requests").select(
                "employee_id, start_date, end_date"
            ).in_("employee_id", team_ids).eq("status", "approved").lte(
                "start_date", tool_input["end_date"]
            ).gte("end_date", tool_input["start_date"]).execute()

            conflict_ids = {r["employee_id"] for r in (overlapping.data or [])}
            conflicts_on_leave = len(conflict_ids)
            coverage_pct = int(((team_size - conflicts_on_leave) / max(team_size, 1)) * 100)

            conflict_names = []
            for m in (team.data or []):
                if m["id"] in conflict_ids:
                    conflict_names.append(f"{m['first_name']} {m['last_name']}")

            return {
                "team_size": team_size,
                "conflicts_on_leave": conflicts_on_leave,
                "conflict_names": conflict_names,
                "coverage_pct": coverage_pct,
            }

        elif tool_name == "get_leave_policy":
            lt = supabase.table("leave_types").select("id, requires_doctor_note").eq(
                "code", tool_input["leave_type_code"]
            ).execute()
            if not lt.data:
                return {"min_notice_days": 2, "auto_approve_below_days": 2, "blackout_periods": []}

            lt_id = lt.data[0]["id"]
            policy_q = supabase.table("leave_policies").select("*").eq("leave_type_id", lt_id)
            if tool_input.get("department_id"):
                policy_q = policy_q.eq("department_id", tool_input["department_id"])
            policy = policy_q.limit(1).execute()

            if policy.data:
                return {**policy.data[0], "requires_doctor_note": lt.data[0].get("requires_doctor_note")}
            return {
                "min_notice_days": 2,
                "auto_approve_below_days": 2,
                "blackout_periods": [],
                "min_team_coverage_pct": 60,
                "requires_doctor_note": lt.data[0].get("requires_doctor_note"),
            }

        elif tool_name == "update_leave_request_status":
            update = {
                "lena_recommendation": tool_input["recommendation"],
                "lena_result": tool_input.get("lena_result", {}),
                "lena_auto_approved": tool_input["auto_approved"],
            }
            if tool_input["auto_approved"]:
                from datetime import datetime
                update["status"] = "approved"
                update["approved_at"] = datetime.utcnow().isoformat()
            else:
                update["status"] = "lena_reviewed"
            supabase.table("leave_requests").update(update).eq("id", payload.request_id).execute()
            return {"updated": True}

        elif tool_name in ("notify_employee", "notify_manager"):
            logger.info(f"[LENA] {tool_name}: {tool_input}")
            return {"notified": True}

        return {"error": f"Unknown tool: {tool_name}"}

    return handle_tool


# ─── Main endpoint ────────────────────────────────────────────────────────────

@router.post("/run", response_model=LenaResult)
async def run_lena(payload: LenaPayload):
    supabase = get_supabase_client()
    input_hash = hash_payload(payload.dict())

    log_entry = supabase.table("agent_logs").insert({
        "agent_id": "lena",
        "trigger": payload.trigger,
        "employee_id": payload.employee_id,
        "input_hash": input_hash,
        "status": "running",
    }).execute()
    log_id = log_entry.data[0]["id"]

    try:
        # Notice period check (pre-flight, before Claude)
        notice_days = (date.fromisoformat(payload.start_date) - date.today()).days

        messages = [{
            "role": "user",
            "content": (
                f"Process leave request {payload.request_id}. "
                f"Employee ID: {payload.employee_id}. "
                f"Leave type: {payload.leave_type}. "
                f"Period: {payload.start_date} to {payload.end_date} ({payload.days_requested} days). "
                f"Notice given: {notice_days} days. "
                f"Employee note: {payload.employee_note or 'geen'}. "
                "Use your tools to check balance, team coverage, and policy. "
                "Return your decision as JSON."
            )
        }]

        result = run_agent(
            agent_id="lena",
            messages=messages,
            tools=LENA_TOOLS,
            tool_handler=make_tool_handler(payload),
            max_tokens=2048,
        )

        if result["status"] == "failed":
            raise RuntimeError(result.get("error", "Agent failed"))

        parsed = result["parsed"]
        if not parsed:
            raise ValueError("LENA returned non-JSON response")

        supabase.table("agent_logs").update({
            "status": "completed" if not parsed.get("auto_approved") else "completed",
            "result_summary": f"recommendation={parsed.get('recommendation')} coverage={parsed.get('team_coverage_status')}",
            "tokens_used": result["tokens_used"],
            "duration_ms": result["duration_ms"],
        }).eq("id", log_id).execute()

        return LenaResult(**parsed)

    except Exception as e:
        logger.error(f"[LENA] Failed for request {payload.request_id}: {e}")
        supabase.table("agent_logs").update({
            "status": "failed", "error_message": str(e)
        }).eq("id", log_id).execute()

        return LenaResult(
            request_id=payload.request_id,
            recommendation="escalate",
            auto_approved=False,
            reason="LENA kon het verlofverzoek niet verwerken door een technische fout.",
            team_coverage_status="ok",
            conflicts=[],
            manager_briefing="De AI-verwerking is mislukt. Beoordeel dit verlofverzoek handmatig.",
            employee_message="Je verlofverzoek wordt handmatig beoordeeld door je manager. Je hoort zo snel mogelijk van ons.",
        )
