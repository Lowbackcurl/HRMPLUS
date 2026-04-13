"""
FELIX — Expense Auditor & Receipt OCR Agent
Build this first. Clearest I/O, standalone from other agents.

Endpoint: POST /agents/felix/run
Trigger via Celery task in apps/expenses/tasks.py
"""

import base64
import httpx
import logging
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from core.claude_client import run_agent, hash_payload
from core.supabase_client import get_supabase_client

logger = logging.getLogger(__name__)
router = APIRouter()


# ─── Input / Output schemas ──────────────────────────────────────────────────

class FelixPayload(BaseModel):
    trigger: Literal["receipt_uploaded", "claim_submitted"]
    claim_id: str
    employee_id: str
    receipt_storage_path: str | None = None
    amount: float | None = None
    category_id: str | None = None
    description: str | None = None
    date_incurred: str | None = None  # ISO date string


class FelixFlag(BaseModel):
    flag_type: str
    message: str
    severity: Literal["info", "warning", "error"]


class FelixResult(BaseModel):
    claim_id: str
    extracted_data: dict | None
    audit_status: Literal["clean", "flagged", "rejected"]
    auto_approved: bool
    flags: list[FelixFlag]
    recommendation: Literal["auto_approve", "escalate_to_manager", "reject"]
    manager_note: str
    confidence: float


# ─── Tool definitions ─────────────────────────────────────────────────────────

FELIX_TOOLS = [
    {
        "name": "extract_receipt_data",
        "description": "Extract structured data from a receipt image using vision. Returns amount, currency, date, vendor name, and suggested category.",
        "input_schema": {
            "type": "object",
            "required": ["image_base64", "image_media_type"],
            "properties": {
                "image_base64": {"type": "string", "description": "Base64 encoded receipt image"},
                "image_media_type": {"type": "string", "enum": ["image/jpeg", "image/png", "image/webp"]}
            }
        }
    },
    {
        "name": "get_expense_policy",
        "description": "Get the expense policy for a category including max amounts, rules, and policy notes.",
        "input_schema": {
            "type": "object",
            "required": ["category_id"],
            "properties": {
                "category_id": {"type": "string"}
            }
        }
    },
    {
        "name": "check_duplicate_claim",
        "description": "Check if a similar claim was submitted by this employee in the last 30 days.",
        "input_schema": {
            "type": "object",
            "required": ["employee_id"],
            "properties": {
                "employee_id": {"type": "string"},
                "amount": {"type": "number"},
                "vendor": {"type": "string"},
                "date_incurred": {"type": "string"}
            }
        }
    },
    {
        "name": "update_claim_status",
        "description": "Write the audit result back to the expense claim in the database.",
        "input_schema": {
            "type": "object",
            "required": ["claim_id", "status", "ai_audit_result"],
            "properties": {
                "claim_id": {"type": "string"},
                "status": {"type": "string", "enum": ["felix_reviewed", "approved", "rejected"]},
                "ai_audit_result": {"type": "object"},
                "auto_approved": {"type": "boolean"},
                "extracted_data": {"type": "object"}
            }
        }
    },
    {
        "name": "notify_employee",
        "description": "Send a notification to the employee about their claim status.",
        "input_schema": {
            "type": "object",
            "required": ["employee_id", "message", "notification_type"],
            "properties": {
                "employee_id": {"type": "string"},
                "message": {"type": "string"},
                "notification_type": {"type": "string", "enum": ["approved", "flagged", "rejected", "info"]}
            }
        }
    }
]


# ─── Tool handler ─────────────────────────────────────────────────────────────

def make_tool_handler(payload: FelixPayload, receipt_image_b64: str | None):
    """Returns a tool handler closure with access to payload context."""
    supabase = get_supabase_client()

    def handle_tool(tool_name: str, tool_input: dict) -> dict:
        if tool_name == "extract_receipt_data":
            # This is handled before Claude is called — return cached result
            # (image is not passed to tool_handler; Claude got it in the message)
            return {"error": "extract_receipt_data is handled via vision message, not as a tool call"}

        elif tool_name == "get_expense_policy":
            cat_id = tool_input.get("category_id")
            result = supabase.table("expense_categories").select("*").eq("id", cat_id).single().execute()
            if result.data:
                return result.data
            return {"error": f"Category {cat_id} not found"}

        elif tool_name == "check_duplicate_claim":
            from datetime import datetime, timedelta
            cutoff = (datetime.now() - timedelta(days=30)).isoformat()
            result = supabase.table("expense_claims").select("id, amount, date_incurred, description").eq(
                "employee_id", tool_input["employee_id"]
            ).gte("created_at", cutoff).neq("id", payload.claim_id).execute()
            return {"recent_claims": result.data or [], "count": len(result.data or [])}

        elif tool_name == "update_claim_status":
            update_data = {
                "status": tool_input["status"],
                "felix_audit_status": tool_input["ai_audit_result"].get("audit_status"),
                "felix_result": tool_input["ai_audit_result"],
                "felix_auto_approved": tool_input.get("auto_approved", False),
            }
            if tool_input.get("extracted_data"):
                update_data["felix_extracted_data"] = tool_input["extracted_data"]
            supabase.table("expense_claims").update(update_data).eq("id", payload.claim_id).execute()
            return {"updated": True}

        elif tool_name == "notify_employee":
            # Trigger Django notification via internal HTTP call
            # In production: post to Django /api/v1/notifications/internal/
            logger.info(f"[FELIX] Notify {tool_input['employee_id']}: {tool_input['notification_type']}")
            return {"notified": True}

        return {"error": f"Unknown tool: {tool_name}"}

    return handle_tool


# ─── Main endpoint ────────────────────────────────────────────────────────────

@router.post("/run", response_model=FelixResult)
async def run_felix(payload: FelixPayload):
    """
    Main FELIX endpoint.
    Called by Django Celery task: apps.expenses.tasks.trigger_felix
    """
    supabase = get_supabase_client()
    input_hash = hash_payload(payload.dict())

    # Log run start
    log_entry = supabase.table("agent_logs").insert({
        "agent_id": "felix",
        "trigger": payload.trigger,
        "employee_id": payload.employee_id,
        "input_hash": input_hash,
        "status": "running",
    }).execute()
    log_id = log_entry.data[0]["id"]

    receipt_b64 = None
    messages = []

    try:
        # ── Receipt trigger: download image and pass to Claude vision ──
        if payload.trigger == "receipt_uploaded" and payload.receipt_storage_path:
            signed = supabase.storage.from_("expense-receipts").create_signed_url(
                payload.receipt_storage_path, 300
            )
            async with httpx.AsyncClient() as client:
                img_response = await client.get(signed["signedURL"])
                receipt_b64 = base64.b64encode(img_response.content).decode()
                # Detect media type
                content_type = img_response.headers.get("content-type", "image/jpeg")
                media_type = content_type.split(";")[0].strip()

            messages = [{
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": media_type,
                            "data": receipt_b64,
                        }
                    },
                    {
                        "type": "text",
                        "text": (
                            f"This is a receipt uploaded for expense claim ID: {payload.claim_id}. "
                            f"Employee ID: {payload.employee_id}. "
                            f"Extract all relevant data and audit the claim against company policy. "
                            f"Category ID to check: {payload.category_id or 'unknown — suggest based on receipt'}. "
                            "Return your result as valid JSON matching the output schema."
                        )
                    }
                ]
            }]
            # Immediately clear from memory after building message
            receipt_b64 = None

        # ── Claim submitted trigger ──
        else:
            messages = [{
                "role": "user",
                "content": (
                    f"Audit expense claim {payload.claim_id}. "
                    f"Employee: {payload.employee_id}. "
                    f"Amount: €{payload.amount}. "
                    f"Category: {payload.category_id}. "
                    f"Date: {payload.date_incurred}. "
                    f"Description: {payload.description}. "
                    "Check policy compliance, detect duplicates, and return audit result as JSON."
                )
            }]

        # ── Run FELIX ──
        result = run_agent(
            agent_id="felix",
            messages=messages,
            tools=FELIX_TOOLS,
            tool_handler=make_tool_handler(payload, None),
            max_tokens=2048,
        )

        if result["status"] == "failed":
            raise RuntimeError(result.get("error", "Agent failed"))

        parsed = result["parsed"]
        if not parsed:
            raise ValueError("FELIX returned non-JSON response")

        # ── Apply hard auto-approval rules (post-Claude) ──
        auto_approved = False
        if (
            parsed.get("audit_status") == "clean"
            and payload.amount is not None
            and payload.amount <= 75.0
            and not parsed.get("flags")
        ):
            auto_approved = True
            parsed["auto_approved"] = True
            parsed["recommendation"] = "auto_approve"

        # ── Update log ──
        supabase.table("agent_logs").update({
            "status": "completed",
            "result_summary": f"audit={parsed.get('audit_status')} auto_approved={auto_approved}",
            "tokens_used": result["tokens_used"],
            "duration_ms": result["duration_ms"],
        }).eq("id", log_id).execute()

        return FelixResult(**parsed)

    except Exception as e:
        logger.error(f"[FELIX] Failed for claim {payload.claim_id}: {e}")
        supabase.table("agent_logs").update({
            "status": "failed",
            "error_message": str(e),
        }).eq("id", log_id).execute()

        # Graceful fallback — escalate to manager, never block the workflow
        return FelixResult(
            claim_id=payload.claim_id,
            extracted_data=None,
            audit_status="flagged",
            auto_approved=False,
            flags=[FelixFlag(
                flag_type="agent_error",
                message="FELIX kon de claim niet verwerken — handmatige beoordeling vereist.",
                severity="warning"
            )],
            recommendation="escalate_to_manager",
            manager_note="De AI-controle is mislukt door een technische fout. Beoordeel deze declaratie handmatig.",
            confidence=0.0,
        )
