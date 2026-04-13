"""
ARIA — Autonomous Recruitment Intelligence Agent
Endpoint: POST /agents/aria/run
Triggered by: apps.recruitment.tasks.on_cv_uploaded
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

class AriaPayload(BaseModel):
    trigger: Literal["cv_uploaded"]
    application_id: str
    job_id: str
    cv_text: str            # pre-extracted text (never raw PDF bytes)
    candidate_name: str
    candidate_email: str


class AriaResult(BaseModel):
    application_id: str
    candidate_name: str
    extracted_profile: dict
    job_match_score: int    # 0–100
    match_breakdown: dict
    recruiter_briefing: str # 150-word Dutch summary
    recommended_stage: str  # screening / interview / reject
    red_flags: list[str]
    green_flags: list[str]


# ─── Tools ───────────────────────────────────────────────────────────────────

ARIA_TOOLS = [
    {
        "name": "get_job_requirements",
        "description": "Fetch the job posting: required skills, experience, must-haves, and nice-to-haves.",
        "input_schema": {
            "type": "object",
            "required": ["job_id"],
            "properties": {"job_id": {"type": "string"}}
        }
    },
    {
        "name": "get_existing_team_skills",
        "description": "Get current team composition for gap/diversity fit analysis.",
        "input_schema": {
            "type": "object",
            "required": ["department_id"],
            "properties": {"department_id": {"type": "string"}}
        }
    },
    {
        "name": "update_application_record",
        "description": "Write extracted profile, score, and briefing back to the application record.",
        "input_schema": {
            "type": "object",
            "required": ["application_id", "aria_score", "aria_result", "aria_briefing", "aria_recommended_stage"],
            "properties": {
                "application_id": {"type": "string"},
                "aria_score": {"type": "integer"},
                "aria_result": {"type": "object"},
                "aria_briefing": {"type": "string"},
                "aria_recommended_stage": {"type": "string"}
            }
        }
    },
    {
        "name": "notify_recruiter",
        "description": "Notify HR recruiter that ARIA screening is complete.",
        "input_schema": {
            "type": "object",
            "required": ["application_id", "candidate_name", "score"],
            "properties": {
                "application_id": {"type": "string"},
                "candidate_name": {"type": "string"},
                "score": {"type": "integer"},
                "recommended_stage": {"type": "string"}
            }
        }
    }
]


# ─── Tool handler ─────────────────────────────────────────────────────────────

def make_tool_handler(payload: AriaPayload):
    supabase = get_supabase_client()

    def handle_tool(tool_name: str, tool_input: dict) -> dict:
        if tool_name == "get_job_requirements":
            result = supabase.table("jobs").select(
                "title, description, requirements, nice_to_haves, required_skills, "
                "required_experience_years, department_id"
            ).eq("id", tool_input["job_id"]).single().execute()
            return result.data or {"error": "Job not found"}

        elif tool_name == "get_existing_team_skills":
            emps = supabase.table("employees").select(
                "first_name, last_name, job_title"
            ).eq("department_id", tool_input["department_id"]).eq("status", "active").execute()
            return {"team_members": emps.data or [], "count": len(emps.data or [])}

        elif tool_name == "update_application_record":
            supabase.table("applications").update({
                "aria_score": tool_input["aria_score"],
                "aria_result": tool_input["aria_result"],
                "aria_briefing": tool_input["aria_briefing"],
                "aria_recommended_stage": tool_input["aria_recommended_stage"],
            }).eq("id", payload.application_id).execute()
            return {"updated": True}

        elif tool_name == "notify_recruiter":
            logger.info(f"[ARIA] Notify recruiter: {tool_input['candidate_name']} score={tool_input['score']}")
            return {"notified": True}

        return {"error": f"Unknown tool: {tool_name}"}

    return handle_tool


# ─── Main endpoint ────────────────────────────────────────────────────────────

@router.post("/run", response_model=AriaResult)
async def run_aria(payload: AriaPayload):
    supabase = get_supabase_client()
    input_hash = hash_payload({"application_id": payload.application_id, "job_id": payload.job_id})

    log_entry = supabase.table("agent_logs").insert({
        "agent_id": "aria",
        "trigger": payload.trigger,
        "input_hash": input_hash,
        "status": "running",
    }).execute()
    log_id = log_entry.data[0]["id"]

    try:
        messages = [{
            "role": "user",
            "content": (
                f"Screen candidate for application {payload.application_id}.\n"
                f"Candidate: {payload.candidate_name} ({payload.candidate_email})\n"
                f"Job ID: {payload.job_id}\n\n"
                f"CV TEXT:\n{payload.cv_text[:8000]}\n\n"
                "Use get_job_requirements then score and brief the recruiter. Return JSON."
            )
        }]

        result = run_agent(
            agent_id="aria",
            messages=messages,
            tools=ARIA_TOOLS,
            tool_handler=make_tool_handler(payload),
            max_tokens=2048,
        )

        if result["status"] == "failed":
            raise RuntimeError(result.get("error", "Agent failed"))

        parsed = result["parsed"]
        if not parsed:
            raise ValueError("ARIA returned non-JSON response")

        supabase.table("agent_logs").update({
            "status": "completed",
            "result_summary": f"score={parsed.get('job_match_score')} stage={parsed.get('recommended_stage')}",
            "tokens_used": result["tokens_used"],
            "duration_ms": result["duration_ms"],
        }).eq("id", log_id).execute()

        return AriaResult(**parsed)

    except Exception as e:
        logger.error(f"[ARIA] Failed for application {payload.application_id}: {e}")
        supabase.table("agent_logs").update({
            "status": "failed", "error_message": str(e)
        }).eq("id", log_id).execute()

        return AriaResult(
            application_id=payload.application_id,
            candidate_name=payload.candidate_name,
            extracted_profile={},
            job_match_score=0,
            match_breakdown={},
            recruiter_briefing="ARIA kon de screening niet voltooien. Beoordeel het CV handmatig.",
            recommended_stage="screening",
            red_flags=["ARIA screening mislukt — handmatige review vereist"],
            green_flags=[],
        )
