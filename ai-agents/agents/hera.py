"""
HERA — HR Employee Chatbot
Endpoint: POST /agents/hera/run
Triggered by: every employee chat message (REST or WebSocket)

Conversational RAG agent (max_tokens=1024). Responds in Dutch by default,
switches to English if the employee writes in English.

Privacy guardrails: never reveal another employee's personal data.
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

class HeraPayload(BaseModel):
    trigger: Literal["chat_message"]
    employee_id: str
    message: str
    conversation_history: list = []     # last 10 messages
    language: str = "nl"               # nl / en (auto-detected by Claude)


class HeraResult(BaseModel):
    employee_id: str
    response: str
    sources_used: list[str]             # knowledge base source titles
    actions_taken: list[str]            # e.g. ["leave_request_submitted"]
    escalated: bool
    escalation_reason: str | None
    suggested_followups: list[str]      # 1–3 follow-up question suggestions


# ─── Tools ───────────────────────────────────────────────────────────────────

HERA_TOOLS = [
    {
        "name": "search_knowledge_base",
        "description": (
            "Search the HR knowledge base for policy information using semantic similarity. "
            "Always use this before answering company-specific policy questions."
        ),
        "input_schema": {
            "type": "object",
            "required": ["query"],
            "properties": {
                "query": {"type": "string", "description": "Search query in natural language"},
                "top_k": {"type": "integer", "default": 5}
            }
        }
    },
    {
        "name": "get_employee_leave_balance",
        "description": "Get the requesting employee's own leave balance by type. Never use for other employees.",
        "input_schema": {
            "type": "object",
            "required": ["employee_id"],
            "properties": {
                "employee_id": {"type": "string"},
                "leave_type_code": {"type": "string"}
            }
        }
    },
    {
        "name": "get_employee_payslip_info",
        "description": (
            "Get a summary of the employee's last payslip (gross/net totals only — no line items). "
            "Only for the requesting employee's own data."
        ),
        "input_schema": {
            "type": "object",
            "required": ["employee_id"],
            "properties": {
                "employee_id": {"type": "string"}
            }
        }
    },
    {
        "name": "submit_leave_request",
        "description": "Submit a leave request on behalf of the employee via the LENA pipeline.",
        "input_schema": {
            "type": "object",
            "required": ["employee_id", "leave_type", "start_date", "end_date"],
            "properties": {
                "employee_id": {"type": "string"},
                "leave_type": {"type": "string"},
                "start_date": {"type": "string", "description": "ISO date"},
                "end_date": {"type": "string", "description": "ISO date"},
                "employee_note": {"type": "string"}
            }
        }
    },
    {
        "name": "submit_expense_claim",
        "description": "Submit an expense claim on behalf of the employee via the FELIX pipeline.",
        "input_schema": {
            "type": "object",
            "required": ["employee_id", "amount", "category_id", "description", "date_incurred"],
            "properties": {
                "employee_id": {"type": "string"},
                "amount": {"type": "number"},
                "category_id": {"type": "string"},
                "description": {"type": "string"},
                "date_incurred": {"type": "string"}
            }
        }
    },
    {
        "name": "get_company_calendar",
        "description": "Get upcoming company holidays, events, and important HR deadlines.",
        "input_schema": {
            "type": "object",
            "properties": {
                "from_date": {"type": "string", "description": "ISO date"},
                "to_date": {"type": "string", "description": "ISO date"}
            }
        }
    },
    {
        "name": "escalate_to_hr_human",
        "description": (
            "Create an HR support ticket for a human to follow up. Use when: confidence is low, "
            "employee seems distressed, question involves legal/discrimination/complaints, "
            "or no relevant knowledge base results found."
        ),
        "input_schema": {
            "type": "object",
            "required": ["employee_id", "question_summary", "reason"],
            "properties": {
                "employee_id": {"type": "string"},
                "question_summary": {"type": "string"},
                "reason": {
                    "type": "string",
                    "enum": ["low_confidence", "distress", "legal", "no_kb_results", "complaint", "other"]
                },
                "priority": {"type": "string", "enum": ["low", "medium", "high"], "default": "medium"}
            }
        }
    }
]


# ─── Tool handler ─────────────────────────────────────────────────────────────

def make_tool_handler(payload: HeraPayload):
    supabase = get_supabase_client()
    sources_used = []
    actions_taken = []
    escalated = False
    escalation_reason = None

    def handle_tool(tool_name: str, tool_input: dict) -> dict:
        nonlocal escalated, escalation_reason

        if tool_name == "search_knowledge_base":
            # Text search fallback (pgvector similarity search requires embedding API)
            # In production, embed the query and use pgvector cosine similarity
            query = tool_input["query"]
            top_k = tool_input.get("top_k", 5)

            result = supabase.table("knowledge_chunks").select(
                "content, source_title, source_type"
            ).ilike("content", f"%{query.split()[0]}%").limit(top_k).execute()

            chunks = result.data or []
            for c in chunks:
                title = c.get("source_title", "Onbekend")
                if title not in sources_used:
                    sources_used.append(title)

            return {
                "results": [
                    {
                        "content": c["content"],
                        "source": c.get("source_title", ""),
                        "type": c.get("source_type", ""),
                    }
                    for c in chunks
                ],
                "count": len(chunks),
                "note": "Results are keyword-matched. Production uses pgvector cosine similarity." if not chunks else None,
            }

        elif tool_name == "get_employee_leave_balance":
            # Enforce: only requesting employee's own data
            if tool_input["employee_id"] != payload.employee_id:
                logger.warning(
                    f"[HERA] Privacy violation attempt: employee {payload.employee_id} "
                    f"tried to access leave balance of {tool_input['employee_id']}"
                )
                return {"error": "Je kunt alleen je eigen verlofbalans opvragen."}

            from datetime import date
            year = date.today().year
            leave_type_code = tool_input.get("leave_type_code")

            query = supabase.table("leave_balances").select(
                "leave_type_id, entitled_days, used_days, pending_days"
            ).eq("employee_id", payload.employee_id).eq("year", year)

            if leave_type_code:
                lt = supabase.table("leave_types").select("id, name").eq(
                    "code", leave_type_code
                ).execute()
                if lt.data:
                    query = query.eq("leave_type_id", lt.data[0]["id"])

            result = query.execute()
            balances = result.data or []

            enriched = []
            for b in balances:
                remaining = float(b["entitled_days"]) - float(b["used_days"]) - float(b["pending_days"])
                lt_info = supabase.table("leave_types").select("name, code").eq(
                    "id", b["leave_type_id"]
                ).single().execute()
                enriched.append({
                    "type": lt_info.data.get("name") if lt_info.data else b["leave_type_id"],
                    "entitled": b["entitled_days"],
                    "used": b["used_days"],
                    "pending": b["pending_days"],
                    "remaining": round(remaining, 1),
                })
            return {"balances": enriched, "year": year}

        elif tool_name == "get_employee_payslip_info":
            if tool_input["employee_id"] != payload.employee_id:
                return {"error": "Je kunt alleen je eigen salarisstrook opvragen."}

            result = supabase.table("payroll_records").select(
                "period_month, gross_salary, net_pay, status, paid_at"
            ).eq("employee_id", payload.employee_id).eq(
                "status", "paid"
            ).order("period_month", desc=True).limit(1).execute()

            if result.data:
                p = result.data[0]
                return {
                    "period": p["period_month"],
                    "gross": float(p["gross_salary"]),
                    "net": float(p["net_pay"]),
                    "paid_at": p["paid_at"],
                    "note": "Volledige salarisstrook is beschikbaar in de Salarisstroken sectie.",
                }
            return {"note": "Geen uitbetaalde salarisstroken gevonden."}

        elif tool_name == "submit_leave_request":
            if tool_input["employee_id"] != payload.employee_id:
                return {"error": "Je kunt alleen verlof aanvragen voor jezelf."}

            from datetime import date, datetime
            start = date.fromisoformat(tool_input["start_date"])
            end = date.fromisoformat(tool_input["end_date"])
            days = (end - start).days + 1

            # Create the leave request
            lr = supabase.table("leave_requests").insert({
                "employee_id": payload.employee_id,
                "leave_type_code": tool_input["leave_type"],
                "start_date": tool_input["start_date"],
                "end_date": tool_input["end_date"],
                "days_requested": days,
                "employee_note": tool_input.get("employee_note", ""),
                "status": "pending",
                "submitted_via": "hera_chat",
            }).execute()

            request_id = lr.data[0]["id"] if lr.data else None
            actions_taken.append(f"leave_request_submitted:{request_id}")
            logger.info(f"[HERA] Leave request {request_id} created for employee {payload.employee_id}")
            return {"submitted": True, "request_id": request_id, "days": days}

        elif tool_name == "submit_expense_claim":
            if tool_input["employee_id"] != payload.employee_id:
                return {"error": "Je kunt alleen declaraties voor jezelf indienen."}

            claim = supabase.table("expense_claims").insert({
                "employee_id": payload.employee_id,
                "amount": tool_input["amount"],
                "category_id": tool_input["category_id"],
                "description": tool_input["description"],
                "date_incurred": tool_input["date_incurred"],
                "status": "pending",
                "submitted_via": "hera_chat",
            }).execute()

            claim_id = claim.data[0]["id"] if claim.data else None
            actions_taken.append(f"expense_claim_submitted:{claim_id}")
            return {"submitted": True, "claim_id": claim_id}

        elif tool_name == "get_company_calendar":
            from datetime import date
            from_date = tool_input.get("from_date", date.today().isoformat())
            to_date = tool_input.get("to_date", None)

            query = supabase.table("company_events").select(
                "title, event_date, event_type, description"
            ).gte("event_date", from_date)

            if to_date:
                query = query.lte("event_date", to_date)

            result = query.order("event_date").limit(10).execute()
            return {"events": result.data or []}

        elif tool_name == "escalate_to_hr_human":
            nonlocal escalated, escalation_reason
            escalated = True
            escalation_reason = tool_input.get("reason", "other")
            priority = tool_input.get("priority", "medium")
            logger.info(
                f"[HERA] HR escalation: employee={payload.employee_id} "
                f"reason={escalation_reason} priority={priority}"
            )
            # In production: create HR ticket via Django API
            actions_taken.append("escalated_to_hr")
            return {"escalated": True, "priority": priority}

        return {"error": f"Unknown tool: {tool_name}"}

    handle_tool._sources = sources_used
    handle_tool._actions = actions_taken
    handle_tool._escalated = lambda: escalated
    handle_tool._escalation_reason = lambda: escalation_reason

    return handle_tool


# ─── Main endpoint ────────────────────────────────────────────────────────────

@router.post("/run", response_model=HeraResult)
async def run_hera(payload: HeraPayload):
    supabase = get_supabase_client()
    # Hash the message for audit — never log raw message text
    input_hash = hash_payload({"employee_id": payload.employee_id, "message": payload.message})

    log_entry = supabase.table("agent_logs").insert({
        "agent_id": "hera",
        "trigger": payload.trigger,
        "employee_id": payload.employee_id,
        "input_hash": input_hash,
        "status": "running",
    }).execute()
    log_id = log_entry.data[0]["id"]

    try:
        # Build conversation with context
        messages = list(payload.conversation_history)
        messages.append({
            "role": "user",
            "content": payload.message
        })

        tool_handler = make_tool_handler(payload)

        result = run_agent(
            agent_id="hera",
            messages=messages,
            tools=HERA_TOOLS,
            tool_handler=tool_handler,
            max_tokens=1024,
        )

        if result["status"] == "failed":
            raise RuntimeError(result.get("error", "Agent failed"))

        response_text = result["text"]

        # Generate suggested follow-ups (simple heuristic — HERA's response informs these)
        followups = []
        if "verlof" in response_text.lower() or "vakantie" in response_text.lower():
            followups.append("Hoeveel verlofdagen heb ik nog?")
        if "declaratie" in response_text.lower() or "kosten" in response_text.lower():
            followups.append("Hoe dien ik een declaratie in?")
        if not followups:
            followups.append("Kan ik nog iets anders voor je doen?")

        supabase.table("agent_logs").update({
            "status": "completed",
            "result_summary": f"escalated={tool_handler._escalated()} sources={len(tool_handler._sources)}",
            "tokens_used": result["tokens_used"],
            "duration_ms": result["duration_ms"],
        }).eq("id", log_id).execute()

        return HeraResult(
            employee_id=payload.employee_id,
            response=response_text,
            sources_used=tool_handler._sources,
            actions_taken=tool_handler._actions,
            escalated=tool_handler._escalated(),
            escalation_reason=tool_handler._escalation_reason() or None,
            suggested_followups=followups[:3],
        )

    except Exception as e:
        logger.error(f"[HERA] Failed for employee {payload.employee_id}: {e}")
        supabase.table("agent_logs").update({
            "status": "failed", "error_message": str(e)
        }).eq("id", log_id).execute()

        return HeraResult(
            employee_id=payload.employee_id,
            response=(
                "Er is een technische fout opgetreden. Probeer het opnieuw of "
                "neem direct contact op met HR via hr@bedrijf.nl."
            ),
            sources_used=[],
            actions_taken=[],
            escalated=True,
            escalation_reason="agent_failure",
            suggested_followups=["Neem contact op met HR"],
        )
