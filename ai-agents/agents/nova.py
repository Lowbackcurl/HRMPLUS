"""
NOVA — Onboarding Guide Agent
Endpoint: POST /agents/nova/run
Triggered by: apps.employees.tasks.on_employee_created

Conversational agent (max_tokens=1024). Scoped to onboarding only.
Proactively sends welcome + checklist on day 1, then answers onboarding questions.
"""

import logging
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from core.claude_client import run_agent, hash_payload
from core.supabase_client import get_supabase_client

logger = logging.getLogger(__name__)
router = APIRouter()


# ─── Schemas ─────────────────────────────────────────────────────────────────

class NovaPayload(BaseModel):
    trigger: Literal["employee_created", "onboarding_message"]
    employee_id: str
    message: str | None = None          # populated for onboarding_message
    conversation_history: list = []     # last 10 messages for context


class NovaResult(BaseModel):
    employee_id: str
    trigger: str
    response: str                       # NOVA's conversational reply
    checklist_progress: dict            # {total, completed, pending_items}
    actions_taken: list[str]            # e.g. ["welcome_email_sent", "item_marked_done"]
    escalated: bool
    escalation_reason: str | None


# ─── Tools ───────────────────────────────────────────────────────────────────

NOVA_TOOLS = [
    {
        "name": "get_employee_profile",
        "description": "Get the new employee's name, role, department, start date, and manager.",
        "input_schema": {
            "type": "object",
            "required": ["employee_id"],
            "properties": {
                "employee_id": {"type": "string"}
            }
        }
    },
    {
        "name": "get_onboarding_checklist",
        "description": "Get the personalised onboarding checklist for the employee with item status.",
        "input_schema": {
            "type": "object",
            "required": ["employee_id"],
            "properties": {
                "employee_id": {"type": "string"}
            }
        }
    },
    {
        "name": "mark_checklist_item_done",
        "description": "Mark an onboarding checklist item as completed.",
        "input_schema": {
            "type": "object",
            "required": ["employee_id", "item_key"],
            "properties": {
                "employee_id": {"type": "string"},
                "item_key": {"type": "string", "description": "Unique key of the checklist item"}
            }
        }
    },
    {
        "name": "get_hr_policy",
        "description": "Retrieve company HR policy text by topic to answer employee questions accurately.",
        "input_schema": {
            "type": "object",
            "required": ["topic"],
            "properties": {
                "topic": {
                    "type": "string",
                    "description": "Policy topic, e.g. 'leave', 'expenses', 'dress_code', 'remote_work'"
                }
            }
        }
    },
    {
        "name": "escalate_to_hr",
        "description": "Flag a question for human HR follow-up when NOVA cannot answer confidently.",
        "input_schema": {
            "type": "object",
            "required": ["employee_id", "question", "reason"],
            "properties": {
                "employee_id": {"type": "string"},
                "question": {"type": "string"},
                "reason": {"type": "string"}
            }
        }
    },
    {
        "name": "send_welcome_email",
        "description": "Trigger the welcome email to the new employee via Resend.",
        "input_schema": {
            "type": "object",
            "required": ["employee_id"],
            "properties": {
                "employee_id": {"type": "string"},
                "custom_message": {"type": "string"}
            }
        }
    }
]


# ─── Tool handler ─────────────────────────────────────────────────────────────

def make_tool_handler(payload: NovaPayload):
    supabase = get_supabase_client()
    actions_taken = []
    escalated = False
    escalation_reason = None

    def handle_tool(tool_name: str, tool_input: dict) -> dict:
        nonlocal escalated, escalation_reason

        if tool_name == "get_employee_profile":
            result = supabase.table("employees").select(
                "id, first_name, last_name, job_title, department_id, start_date, manager_id, status"
            ).eq("id", tool_input["employee_id"]).single().execute()
            if not result.data:
                return {"error": "Employee not found"}
            emp = result.data
            # Resolve department name
            if emp.get("department_id"):
                dept = supabase.table("departments").select("name").eq(
                    "id", emp["department_id"]
                ).single().execute()
                emp["department_name"] = dept.data.get("name") if dept.data else None
            return emp

        elif tool_name == "get_onboarding_checklist":
            # Default checklist items stored as JSONB on employee record or separate table
            result = supabase.table("employees").select(
                "onboarding_checklist"
            ).eq("id", tool_input["employee_id"]).single().execute()

            if result.data and result.data.get("onboarding_checklist"):
                checklist = result.data["onboarding_checklist"]
            else:
                # Default checklist for all new hires
                checklist = {
                    "sign_contract": {"label": "Arbeidscontract ondertekend", "done": False},
                    "id_document": {"label": "Identiteitsbewijs aangeleverd", "done": False},
                    "bank_details": {"label": "Bankgegevens ingevoerd", "done": False},
                    "it_setup": {"label": "Laptop en toegang ingericht", "done": False},
                    "meet_team": {"label": "Kennismaking met team gepland", "done": False},
                    "hr_intro": {"label": "Intro HR-gesprek", "done": False},
                    "policy_read": {"label": "Personeelshandboek gelezen", "done": False},
                }

            total = len(checklist)
            completed = sum(1 for v in checklist.values() if v.get("done"))
            pending = [v["label"] for v in checklist.values() if not v.get("done")]

            return {
                "checklist": checklist,
                "total": total,
                "completed": completed,
                "pending_count": total - completed,
                "pending_items": pending,
            }

        elif tool_name == "mark_checklist_item_done":
            emp = supabase.table("employees").select("onboarding_checklist").eq(
                "id", tool_input["employee_id"]
            ).single().execute()

            checklist = (emp.data or {}).get("onboarding_checklist", {})
            item_key = tool_input["item_key"]

            if item_key in checklist:
                checklist[item_key]["done"] = True
                supabase.table("employees").update(
                    {"onboarding_checklist": checklist}
                ).eq("id", tool_input["employee_id"]).execute()
                actions_taken.append(f"checklist_item_done:{item_key}")
                return {"marked_done": True, "item": item_key}
            return {"error": f"Checklist item '{item_key}' not found"}

        elif tool_name == "get_hr_policy":
            # Search knowledge_chunks for policy topic
            topic = tool_input["topic"]
            result = supabase.table("knowledge_chunks").select(
                "content, source_title"
            ).ilike("content", f"%{topic}%").limit(3).execute()

            if result.data:
                return {
                    "policy_chunks": [
                        {"source": c["source_title"], "content": c["content"]}
                        for c in result.data
                    ]
                }
            return {"note": f"Geen specifiek beleid gevonden voor '{topic}'. Verwijs naar het personeelshandboek."}

        elif tool_name == "escalate_to_hr":
            nonlocal escalated, escalation_reason
            escalated = True
            escalation_reason = tool_input.get("reason", "")
            logger.info(
                f"[NOVA] Escalate to HR: employee={tool_input['employee_id']} "
                f"question={tool_input['question'][:100]} reason={tool_input['reason']}"
            )
            # In production: create HR ticket via Django API
            actions_taken.append("escalated_to_hr")
            return {"escalated": True}

        elif tool_name == "send_welcome_email":
            logger.info(f"[NOVA] Sending welcome email to employee {tool_input['employee_id']}")
            # In production: POST to Django /api/v1/notifications/internal/
            actions_taken.append("welcome_email_sent")
            return {"sent": True}

        return {"error": f"Unknown tool: {tool_name}"}

    # Expose state so the endpoint can read it after tool calls
    handle_tool._actions = actions_taken
    handle_tool._escalated = lambda: escalated
    handle_tool._escalation_reason = lambda: escalation_reason

    return handle_tool


# ─── Main endpoint ────────────────────────────────────────────────────────────

@router.post("/run", response_model=NovaResult)
async def run_nova(payload: NovaPayload):
    supabase = get_supabase_client()
    input_hash = hash_payload({"employee_id": payload.employee_id, "trigger": payload.trigger})

    log_entry = supabase.table("agent_logs").insert({
        "agent_id": "nova",
        "trigger": payload.trigger,
        "employee_id": payload.employee_id,
        "input_hash": input_hash,
        "status": "running",
    }).execute()
    log_id = log_entry.data[0]["id"]

    try:
        # Build conversation messages
        messages = list(payload.conversation_history)

        if payload.trigger == "employee_created":
            messages.append({
                "role": "user",
                "content": (
                    f"A new employee has just been created with ID {payload.employee_id}. "
                    "Get their profile, retrieve their onboarding checklist, send the welcome email, "
                    "and write a warm personalised welcome message explaining what to expect in week 1."
                )
            })
        else:
            messages.append({
                "role": "user",
                "content": (
                    f"Employee {payload.employee_id} says: {payload.message}\n"
                    "Use your tools to answer helpfully. If you're not sure, escalate to HR."
                )
            })

        tool_handler = make_tool_handler(payload)

        result = run_agent(
            agent_id="nova",
            messages=messages,
            tools=NOVA_TOOLS,
            tool_handler=tool_handler,
            max_tokens=1024,
        )

        if result["status"] == "failed":
            raise RuntimeError(result.get("error", "Agent failed"))

        # Get checklist state for response
        checklist_data = {"total": 0, "completed": 0, "pending_items": []}
        try:
            emp = supabase.table("employees").select("onboarding_checklist").eq(
                "id", payload.employee_id
            ).single().execute()
            if emp.data and emp.data.get("onboarding_checklist"):
                cl = emp.data["onboarding_checklist"]
                total = len(cl)
                completed = sum(1 for v in cl.values() if v.get("done"))
                pending = [v["label"] for v in cl.values() if not v.get("done")]
                checklist_data = {"total": total, "completed": completed, "pending_items": pending}
        except Exception:
            pass

        supabase.table("agent_logs").update({
            "status": "completed",
            "result_summary": f"trigger={payload.trigger} escalated={tool_handler._escalated()}",
            "tokens_used": result["tokens_used"],
            "duration_ms": result["duration_ms"],
        }).eq("id", log_id).execute()

        return NovaResult(
            employee_id=payload.employee_id,
            trigger=payload.trigger,
            response=result["text"],
            checklist_progress=checklist_data,
            actions_taken=tool_handler._actions,
            escalated=tool_handler._escalated(),
            escalation_reason=tool_handler._escalation_reason() or None,
        )

    except Exception as e:
        logger.error(f"[NOVA] Failed for employee {payload.employee_id}: {e}")
        supabase.table("agent_logs").update({
            "status": "failed", "error_message": str(e)
        }).eq("id", log_id).execute()

        return NovaResult(
            employee_id=payload.employee_id,
            trigger=payload.trigger,
            response=(
                "Welkom bij het bedrijf! Er is een technische fout opgetreden. "
                "Neem contact op met HR voor hulp bij je onboarding."
            ),
            checklist_progress={"total": 0, "completed": 0, "pending_items": []},
            actions_taken=[],
            escalated=True,
            escalation_reason="NOVA agent failure — manual HR follow-up required",
        )
