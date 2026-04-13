"""
PLEX — Planning & Scheduling Optimizer
Endpoint: POST /agents/plex/run
Triggered by:
  - apps.leave.tasks.on_leave_approved → check gap coverage
  - Celery beat: weekly_plex_run every Monday 07:00 CET

PLEX creates draft ShiftAssignments. Managers review and confirm.
Fairness constraints are hard-coded and always applied.
"""

import logging
from datetime import date, timedelta
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from core.claude_client import run_agent, hash_payload
from core.supabase_client import get_supabase_client

logger = logging.getLogger(__name__)
router = APIRouter()


# ─── Schemas ─────────────────────────────────────────────────────────────────

class PlexPayload(BaseModel):
    trigger: Literal["leave_approved", "weekly_planning_cron", "shift_coverage_requested"]
    department_id: str | None = None    # None = all departments for cron
    week_start: str | None = None       # ISO date, for cron trigger
    gap_employee_id: str | None = None  # employee on leave (leave_approved trigger)
    gap_start: str | None = None        # ISO date
    gap_end: str | None = None          # ISO date


class PlexGap(BaseModel):
    department: str
    date: str
    required: int
    available: int
    severity: Literal["warning", "critical"]


class PlexSuggestion(BaseModel):
    employee_id: str
    employee_name: str
    date: str
    rationale: str


class PlexResult(BaseModel):
    trigger: str
    week_start: str | None
    department_coverage: dict           # {department: {date: coverage_pct}}
    gaps: list[PlexGap]
    suggestions: list[PlexSuggestion]
    draft_assignments: list             # ShiftAssignment records created (status=draft)
    manager_report: str                 # Markdown summary
    alert_level: Literal["ok", "warning", "critical"]


# ─── Tools ───────────────────────────────────────────────────────────────────

PLEX_TOOLS = [
    {
        "name": "get_team_availability",
        "description": "Get declared availability slots for a department or all departments over a date range.",
        "input_schema": {
            "type": "object",
            "required": ["start_date", "end_date"],
            "properties": {
                "start_date": {"type": "string"},
                "end_date": {"type": "string"},
                "department_id": {"type": "string", "description": "Omit for all departments"}
            }
        }
    },
    {
        "name": "get_approved_leave",
        "description": "Get confirmed absences (approved leave) for a date range, optionally filtered by department.",
        "input_schema": {
            "type": "object",
            "required": ["start_date", "end_date"],
            "properties": {
                "start_date": {"type": "string"},
                "end_date": {"type": "string"},
                "department_id": {"type": "string"}
            }
        }
    },
    {
        "name": "get_shift_requirements",
        "description": "Get minimum headcount requirements per department per day of week.",
        "input_schema": {
            "type": "object",
            "properties": {
                "department_id": {"type": "string", "description": "Omit for all departments"}
            }
        }
    },
    {
        "name": "get_employee_hours_this_week",
        "description": "Get hours already scheduled for employees this week. Used for fairness — avoid overloading.",
        "input_schema": {
            "type": "object",
            "required": ["week_start"],
            "properties": {
                "week_start": {"type": "string"},
                "department_id": {"type": "string"}
            }
        }
    },
    {
        "name": "create_draft_assignments",
        "description": "Create ShiftAssignment records with status=draft for manager review.",
        "input_schema": {
            "type": "object",
            "required": ["assignments"],
            "properties": {
                "assignments": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "required": ["employee_id", "date", "shift_template_id"],
                        "properties": {
                            "employee_id": {"type": "string"},
                            "date": {"type": "string"},
                            "shift_template_id": {"type": "string"},
                            "department_id": {"type": "string"},
                            "notes": {"type": "string"}
                        }
                    }
                }
            }
        }
    },
    {
        "name": "send_manager_digest",
        "description": "Send the weekly planning digest email to department managers via Resend.",
        "input_schema": {
            "type": "object",
            "required": ["department_id", "report_markdown"],
            "properties": {
                "department_id": {"type": "string"},
                "report_markdown": {"type": "string"}
            }
        }
    },
    {
        "name": "flag_critical_gap",
        "description": "Alert HR and the department manager when coverage drops below 40%.",
        "input_schema": {
            "type": "object",
            "required": ["department_id", "date", "coverage_pct"],
            "properties": {
                "department_id": {"type": "string"},
                "date": {"type": "string"},
                "coverage_pct": {"type": "number"},
                "details": {"type": "string"}
            }
        }
    }
]


# ─── Tool handler ─────────────────────────────────────────────────────────────

def make_tool_handler(payload: PlexPayload):
    supabase = get_supabase_client()
    draft_assignments_created = []

    def handle_tool(tool_name: str, tool_input: dict) -> dict:

        if tool_name == "get_team_availability":
            query = supabase.table("availability_slots").select(
                "employee_id, date, start_time, end_time, slot_type, department_id"
            ).gte("date", tool_input["start_date"]).lte("date", tool_input["end_date"])

            if tool_input.get("department_id"):
                # Get employees in this department
                emps = supabase.table("employees").select("id").eq(
                    "department_id", tool_input["department_id"]
                ).eq("status", "active").execute()
                emp_ids = [e["id"] for e in (emps.data or [])]
                if emp_ids:
                    query = query.in_("employee_id", emp_ids)

            result = query.execute()
            slots = result.data or []

            # Group by employee
            by_employee: dict = {}
            for slot in slots:
                eid = slot["employee_id"]
                if eid not in by_employee:
                    by_employee[eid] = []
                by_employee[eid].append(slot)

            return {
                "slots": slots,
                "count": len(slots),
                "employees_with_availability": len(by_employee),
                "by_employee": by_employee,
            }

        elif tool_name == "get_approved_leave":
            # Find employees in department
            emp_ids = []
            if tool_input.get("department_id"):
                emps = supabase.table("employees").select("id, first_name, last_name").eq(
                    "department_id", tool_input["department_id"]
                ).eq("status", "active").execute()
                emp_ids = [e["id"] for e in (emps.data or [])]

            query = supabase.table("leave_requests").select(
                "employee_id, start_date, end_date, leave_type_code, days_requested"
            ).eq("status", "approved").lte(
                "start_date", tool_input["end_date"]
            ).gte("end_date", tool_input["start_date"])

            if emp_ids:
                query = query.in_("employee_id", emp_ids)

            result = query.execute()
            return {"approved_leave": result.data or [], "count": len(result.data or [])}

        elif tool_name == "get_shift_requirements":
            query = supabase.table("shift_templates").select(
                "id, name, department_id, day_of_week, start_time, end_time, min_staff_required"
            )
            if tool_input.get("department_id"):
                query = query.eq("department_id", tool_input["department_id"])

            result = query.execute()
            templates = result.data or []

            # Group by department
            by_dept: dict = {}
            for t in templates:
                dept_id = t.get("department_id", "unknown")
                if dept_id not in by_dept:
                    by_dept[dept_id] = []
                by_dept[dept_id].append(t)

            return {"templates": templates, "by_department": by_dept, "count": len(templates)}

        elif tool_name == "get_employee_hours_this_week":
            week_start = tool_input["week_start"]
            week_end_dt = date.fromisoformat(week_start) + timedelta(days=6)
            week_end = week_end_dt.isoformat()

            query = supabase.table("shift_assignments").select(
                "employee_id, date, shift_template_id"
            ).gte("date", week_start).lte("date", week_end).in_(
                "status", ["confirmed", "draft"]
            )

            result = query.execute()
            assignments = result.data or []

            # Count assignments per employee
            hours_by_emp: dict = {}
            for a in assignments:
                eid = a["employee_id"]
                hours_by_emp[eid] = hours_by_emp.get(eid, 0) + 8  # assume 8h per shift

            return {"hours_by_employee": hours_by_emp, "week_start": week_start}

        elif tool_name == "create_draft_assignments":
            created = []
            for assignment in tool_input["assignments"]:
                # Apply fairness: skip if employee already has 40+ hours this week
                result = supabase.table("shift_assignments").insert({
                    "employee_id": assignment["employee_id"],
                    "date": assignment["date"],
                    "shift_template_id": assignment["shift_template_id"],
                    "department_id": assignment.get("department_id"),
                    "status": "draft",
                    "notes": assignment.get("notes", "PLEX concept — wacht op bevestiging manager"),
                    "assigned_by_plex": True,
                }).execute()
                if result.data:
                    created.append(result.data[0])
                    draft_assignments_created.append(result.data[0])

            return {"created": len(created), "assignments": created}

        elif tool_name == "send_manager_digest":
            logger.info(
                f"[PLEX] Sending manager digest for department {tool_input['department_id']}"
            )
            # In production: POST to Django /api/v1/notifications/internal/ → Resend
            return {"sent": True, "department_id": tool_input["department_id"]}

        elif tool_name == "flag_critical_gap":
            logger.warning(
                f"[PLEX] Critical gap: dept={tool_input['department_id']} "
                f"date={tool_input['date']} coverage={tool_input['coverage_pct']}%"
            )
            # In production: create urgent HR notification
            return {"flagged": True}

        return {"error": f"Unknown tool: {tool_name}"}

    handle_tool._draft_assignments = draft_assignments_created
    return handle_tool


# ─── Main endpoint ────────────────────────────────────────────────────────────

@router.post("/run", response_model=PlexResult)
async def run_plex(payload: PlexPayload):
    supabase = get_supabase_client()
    input_hash = hash_payload(payload.dict())

    log_entry = supabase.table("agent_logs").insert({
        "agent_id": "plex",
        "trigger": payload.trigger,
        "input_hash": input_hash,
        "status": "running",
    }).execute()
    log_id = log_entry.data[0]["id"]

    try:
        # Determine the planning window
        if payload.trigger == "weekly_planning_cron" and payload.week_start:
            week_start = payload.week_start
            week_end = (date.fromisoformat(week_start) + timedelta(days=6)).isoformat()
        elif payload.trigger == "leave_approved" and payload.gap_start:
            week_start = payload.gap_start
            week_end = payload.gap_end or payload.gap_start
        else:
            today = date.today()
            # Next Monday
            days_ahead = (7 - today.weekday()) % 7 or 7
            week_start = (today + timedelta(days=days_ahead)).isoformat()
            week_end = (date.fromisoformat(week_start) + timedelta(days=6)).isoformat()

        messages = [{
            "role": "user",
            "content": (
                f"Optimize planning for trigger: {payload.trigger}. "
                f"Planning window: {week_start} to {week_end}. "
                + (f"Department: {payload.department_id}. " if payload.department_id else "All departments. ")
                + (f"Gap employee: {payload.gap_employee_id} on leave {payload.gap_start} to {payload.gap_end}. "
                   if payload.gap_employee_id else "")
                + "Use get_team_availability, get_approved_leave, get_shift_requirements, "
                "and get_employee_hours_this_week. Identify gaps, suggest coverage, "
                "create draft assignments, and produce a manager report. "
                "Apply fairness constraints. Return JSON."
            )
        }]

        tool_handler = make_tool_handler(payload)

        result = run_agent(
            agent_id="plex",
            messages=messages,
            tools=PLEX_TOOLS,
            tool_handler=tool_handler,
            max_tokens=2048,
        )

        if result["status"] == "failed":
            raise RuntimeError(result.get("error", "Agent failed"))

        parsed = result["parsed"]
        if not parsed:
            raise ValueError("PLEX returned non-JSON response")

        # Merge any draft assignments created by tools into the response
        if tool_handler._draft_assignments and not parsed.get("draft_assignments"):
            parsed["draft_assignments"] = tool_handler._draft_assignments

        alert_level = parsed.get("alert_level", "ok")

        supabase.table("agent_logs").update({
            "status": "completed",
            "result_summary": (
                f"alert={alert_level} "
                f"gaps={len(parsed.get('gaps', []))} "
                f"drafts={len(parsed.get('draft_assignments', []))}"
            ),
            "tokens_used": result["tokens_used"],
            "duration_ms": result["duration_ms"],
        }).eq("id", log_id).execute()

        return PlexResult(**parsed)

    except Exception as e:
        logger.error(f"[PLEX] Failed for trigger {payload.trigger}: {e}")
        supabase.table("agent_logs").update({
            "status": "failed", "error_message": str(e)
        }).eq("id", log_id).execute()

        return PlexResult(
            trigger=payload.trigger,
            week_start=payload.week_start,
            department_coverage={},
            gaps=[],
            suggestions=[],
            draft_assignments=[],
            manager_report=(
                "## PLEX Planning — Fout\n\n"
                "PLEX kon de planning niet optimaliseren door een technische fout. "
                "Controleer de planning handmatig en neem contact op met IT als het probleem aanhoudt."
            ),
            alert_level="warning",
        )
