# HRM+ AI Agents — Specification & Build Guide

Read this file completely before building or modifying any agent. Each agent has a defined trigger, input schema, output schema, tool list, system prompt location, and escalation rules.

All agents share the same base pattern defined in `core/claude_client.py`. Build FELIX first, then LENA, then the rest in order.

---

## Agent roster

| ID | Name | Domain | Trigger | Auto-acts? |
|---|---|---|---|---|
| ARIA | Autonomous Recruitment Intelligence Agent | Recruitment | CV uploaded to Supabase Storage | No — produces ranked shortlist |
| LENA | Leave & Absence Agent | Leave | Leave request submitted | Yes — auto-approves within policy |
| PETRA | Performance Review Agent | Performance | Review cycle opened / check-in logged | No — produces draft for manager |
| NOVA | Onboarding Guide Agent | Onboarding | New employee record created | Yes — sends welcome + checklist |
| HERA | HR Employee Chatbot | All domains | Employee chat message | Yes — responds conversationally |
| PLEX | Planning & Scheduling Optimizer | Planning | Leave approved / Monday 07:00 cron | Yes — creates draft assignments |
| FELIX | Expense Auditor & Receipt OCR | Expenses | Receipt uploaded / claim submitted | Yes — auto-approves within policy |

---

## FELIX — Expense auditor & receipt processor

**Priority: build first.** Clearest I/O, fastest ROI, standalone from other modules.

### Triggers
1. `receipt_uploaded` — fires when employee uploads a receipt to `expense-receipts` bucket
2. `claim_submitted` — fires when employee submits an expense claim for review

### Input schema
```python
class FelixReceiptPayload(BaseModel):
    trigger: Literal["receipt_uploaded", "claim_submitted"]
    claim_id: str                    # UUID of ExpenseClaim
    employee_id: str                 # UUID
    receipt_url: str | None          # Supabase Storage URL (for receipt_uploaded)
    amount: Decimal | None           # Pre-filled by employee (for claim_submitted)
    category_id: str | None
    description: str | None
    date_incurred: date | None
```

### Output schema
```python
class FelixResult(BaseModel):
    claim_id: str
    extracted_data: dict | None      # From receipt OCR: {amount, currency, date, vendor, category}
    audit_status: Literal["clean", "flagged", "rejected"]
    auto_approved: bool
    flags: list[FelixFlag]           # Empty list if clean
    recommendation: Literal["auto_approve", "escalate_to_manager", "reject"]
    manager_note: str                # Pre-written note for manager if escalated
    confidence: float                # 0.0–1.0
```

### Tools
```python
FELIX_TOOLS = [
    {
        "name": "extract_receipt_data",
        "description": "Use Claude vision to extract structured data from a receipt image",
        "input_schema": {
            "type": "object",
            "properties": {
                "image_base64": {"type": "string"},
                "image_media_type": {"type": "string", "enum": ["image/jpeg", "image/png", "image/webp"]}
            }
        }
    },
    {
        "name": "get_expense_policy",
        "description": "Retrieve the expense policy for a given category including limits and rules",
        "input_schema": {
            "type": "object",
            "properties": {
                "category_id": {"type": "string"}
            }
        }
    },
    {
        "name": "check_duplicate_claim",
        "description": "Check if a similar claim was submitted by this employee in the last 30 days",
        "input_schema": {
            "type": "object",
            "properties": {
                "employee_id": {"type": "string"},
                "amount": {"type": "number"},
                "vendor": {"type": "string"},
                "date_incurred": {"type": "string", "format": "date"}
            }
        }
    },
    {
        "name": "update_claim_status",
        "description": "Write the audit result back to the expense claim record",
        "input_schema": {
            "type": "object",
            "properties": {
                "claim_id": {"type": "string"},
                "status": {"type": "string"},
                "ai_audit_result": {"type": "object"},
                "auto_approved": {"type": "boolean"}
            }
        }
    },
    {
        "name": "notify_employee",
        "description": "Send a notification to the employee about their claim status",
        "input_schema": {
            "type": "object",
            "properties": {
                "employee_id": {"type": "string"},
                "message": {"type": "string"},
                "notification_type": {"type": "string", "enum": ["approved", "flagged", "rejected"]}
            }
        }
    }
]
```

### System prompt location
`core/prompts/felix_system.md`

### Auto-approval rules (hard-coded, not AI-decided)
Apply AFTER Claude's audit. Claude recommends; these rules decide:
- `audit_status == "clean"` AND `amount <= 75 EUR` → auto-approve
- `audit_status == "clean"` AND `amount <= category.max_amount` → auto-approve
- Any flag present → escalate to manager
- `confidence < 0.7` on receipt extraction → request employee to re-upload

### Important: receipt image handling
1. Download receipt from Supabase Storage using service role key
2. Convert to base64
3. Pass to Claude vision
4. **Immediately delete the base64 string from memory after Claude returns**
5. Never log base64 data anywhere

---

## LENA — Leave & Absence Agent

### Triggers
1. `leave_request_submitted` — fires when employee submits leave request
2. `leave_conflict_check` — fires when manager wants to check team coverage

### Input schema
```python
class LenaRequestPayload(BaseModel):
    trigger: Literal["leave_request_submitted", "leave_conflict_check"]
    request_id: str
    employee_id: str
    leave_type: str           # annual / sick / parental / unpaid / special
    start_date: date
    end_date: date
    days_requested: int
    employee_note: str | None
```

### Output schema
```python
class LenaResult(BaseModel):
    request_id: str
    recommendation: Literal["auto_approve", "escalate", "reject"]
    auto_approved: bool
    reason: str
    team_coverage_status: Literal["ok", "tight", "critical"]
    conflicts: list[str]       # Names of other employees on leave same period
    manager_briefing: str      # 2–3 sentence summary if escalated
    employee_message: str      # Message sent to employee
```

### Tools
```python
LENA_TOOLS = [
    "get_employee_leave_balance",     # remaining days by type
    "get_team_leave_calendar",        # who else is off in that period
    "get_leave_policy",               # blackout dates, min notice, approval rules
    "get_shift_requirements",         # minimum headcount requirements from PLEX
    "update_leave_request_status",    # write decision back
    "notify_employee",
    "notify_manager"
]
```

### Auto-approval rules
- Balance sufficient AND notice >= policy minimum AND no blackout AND team coverage >= 60% → auto-approve
- Everything OK but team coverage 40–60% → escalate with "coverage tight" note
- Balance insufficient OR blackout period OR coverage < 40% → escalate with reason

---

## ARIA — Autonomous Recruitment Intelligence Agent

### Trigger
`cv_uploaded` — fires when HR uploads a CV to `cv-uploads` bucket, linked to a job posting.

### Input schema
```python
class AriaPayload(BaseModel):
    trigger: Literal["cv_uploaded"]
    application_id: str
    job_id: str
    cv_url: str               # Supabase Storage URL
    candidate_name: str
    candidate_email: str
```

### Output schema
```python
class AriaResult(BaseModel):
    application_id: str
    candidate_name: str
    extracted_profile: dict   # {skills, experience_years, education, languages, previous_roles}
    job_match_score: int      # 0–100
    match_breakdown: dict     # {skills_match, experience_match, education_match}
    recruiter_briefing: str   # 150-word summary for HR
    recommended_stage: str    # pipeline stage: screening / interview / reject
    red_flags: list[str]      # e.g. gaps, mismatched claims
    green_flags: list[str]    # standout qualifications
```

### Tools
```python
ARIA_TOOLS = [
    "extract_cv_text",            # PDF → text via pypdf (pre-processed, not vision)
    "get_job_requirements",       # fetch job posting competencies and must-haves
    "get_existing_team_skills",   # current team skill matrix (for diversity/gap fit)
    "update_application_record",  # write extracted profile + score back
    "advance_pipeline_stage",     # move to recommended stage
    "notify_recruiter"
]
```

### Important
CV text extraction happens in Django (Celery task) BEFORE triggering ARIA. ARIA receives clean text, not a file. Never pass raw PDF bytes to Claude.

---

## PETRA — Performance Review Agent

### Triggers
1. `review_cycle_opened` — fires when HR opens a new review cycle
2. `checkin_logged` — fires when manager logs a check-in note (monthly)

### Input schema
```python
class PetraPayload(BaseModel):
    trigger: Literal["review_cycle_opened", "checkin_logged"]
    employee_id: str
    review_cycle_id: str | None
    period_start: date
    period_end: date
```

### Output schema
```python
class PetraResult(BaseModel):
    employee_id: str
    review_cycle_id: str
    draft_summary: str          # 400-word structured performance summary
    okr_progress: dict          # {completed, in_progress, not_started, score}
    strengths: list[str]        # max 3 bullet points
    development_areas: list[str] # max 3 bullet points
    suggested_rating: str       # exceeds / meets / below / unsatisfactory
    suggested_rating_rationale: str
    manager_edit_note: str      # "This is a draft — please review and adjust before sharing"
```

### Tools
```python
PETRA_TOOLS = [
    "get_employee_okrs",          # OKR status for the period
    "get_checkin_notes",          # all manager check-in notes for period
    "get_peer_feedback",          # 360 feedback submissions
    "get_previous_review",        # last cycle's summary for continuity
    "write_draft_review",         # save draft to performance_reviews table
    "notify_manager"              # alert manager draft is ready
]
```

### Important constraints
PETRA drafts, never finalises. The manager MUST edit and submit. Set `status=draft` always. Never email the draft to the employee — only the manager sees it.

---

## NOVA — Onboarding Guide Agent

### Trigger
`employee_created` — fires when a new employee record is created with `status=onboarding`.

### Behaviour
NOVA is conversational (like HERA) but scoped to the new hire's onboarding checklist. It proactively sends the welcome message and checklist on day 1. After that it answers questions within the onboarding context only, escalating anything outside scope to HR.

### Input schema
```python
class NovaPayload(BaseModel):
    trigger: Literal["employee_created", "onboarding_message"]
    employee_id: str
    message: str | None          # for onboarding_message trigger
    conversation_history: list   # prior messages for context
```

### Tools
```python
NOVA_TOOLS = [
    "get_onboarding_checklist",   # employee's personalised checklist
    "mark_checklist_item_done",   # update checklist progress
    "get_hr_policy",              # retrieve policy doc chunks (RAG)
    "get_employee_profile",       # name, role, department, start date
    "escalate_to_hr",             # flag question for human HR follow-up
    "send_welcome_email"          # triggers Resend via Celery
]
```

---

## HERA — HR Employee Chatbot

### Overview
HERA is the always-on HR assistant for all 150 employees. It uses RAG against the company's HR knowledge base (stored as pgvector embeddings in Supabase). HERA responds in Dutch by default, switching to English if the employee writes in English.

### Trigger
`chat_message` — fires on every employee chat message via WebSocket or REST.

### Input schema
```python
class HeraPayload(BaseModel):
    trigger: Literal["chat_message"]
    employee_id: str
    message: str
    conversation_history: list   # last 10 messages for context window
    language: str = "nl"         # nl / en — auto-detected
```

### RAG pipeline
1. Embed user message using Supabase's `pgvector`
2. Similarity search on `knowledge_chunks` table (top 5 chunks, cosine similarity > 0.75)
3. Inject chunks into Claude context as grounding documents
4. Claude generates response grounded in retrieved chunks
5. If no chunks found with sufficient similarity → escalate to HR human

### Tools
```python
HERA_TOOLS = [
    "search_knowledge_base",      # vector similarity search
    "get_employee_leave_balance",  # personalised data
    "get_employee_payslip_info",   # last payslip summary (no full data)
    "submit_leave_request",        # trigger LENA via chat
    "submit_expense_claim",        # trigger FELIX via chat
    "escalate_to_hr_human",        # create HR ticket for human follow-up
    "get_company_calendar"         # company holidays, events
]
```

### Guardrails
- Never reveal another employee's salary, leave balance, or performance data
- Never make definitive legal or medical statements — always recommend consulting HR
- Always offer to connect to a human HR contact if confidence is low
- Log every conversation (employee_id, message hash, response) for audit — never log full message text in production without explicit consent policy

---

## PLEX — Planning & Scheduling Optimizer

### Triggers
1. `leave_approved` — fires when LENA or a manager approves leave (check for gap)
2. `weekly_planning_cron` — Monday 07:00 CET via Celery beat
3. `shift_coverage_requested` — fires when manager requests coverage suggestions

### Input schema
```python
class PlexPayload(BaseModel):
    trigger: Literal["leave_approved", "weekly_planning_cron", "shift_coverage_requested"]
    department_id: str | None    # None = all departments for cron
    week_start: date | None      # for cron trigger
    gap_employee_id: str | None  # employee on leave (for leave_approved trigger)
    gap_start: date | None
    gap_end: date | None
```

### Output schema
```python
class PlexResult(BaseModel):
    trigger: str
    week_start: date | None
    department_coverage: dict   # {department: {day: coverage_pct}}
    gaps: list[PlexGap]         # undercovered slots
    suggestions: list[PlexSuggestion]  # who can cover what
    draft_assignments: list     # ShiftAssignment records to create (status=draft)
    manager_report: str         # markdown summary for the weekly email
    alert_level: Literal["ok", "warning", "critical"]
```

### Tools
```python
PLEX_TOOLS = [
    "get_team_availability",      # availability slots for date range
    "get_approved_leave",         # confirmed absences
    "get_shift_requirements",     # min headcount per department per day
    "get_employee_hours_this_week", # fairness check — avoid overloading
    "create_draft_assignments",   # write ShiftAssignment with status=draft
    "send_manager_digest",        # weekly planning email via Resend
    "flag_critical_gap"           # alert HR when coverage < 40%
]
```

### Fairness constraints (always apply)
- No employee gets more than 2 weekend shifts in a 4-week period
- No back-to-back long shifts (> 8h) on consecutive days
- Prefer volunteers (employees who declared availability) over assigned

---

## Shared conventions for all agents

### Logging — every agent run writes to `agent_logs` table

```python
# Schema
{
    "id": "uuid",
    "agent_id": "felix | lena | aria | petra | nova | hera | plex",
    "trigger": "receipt_uploaded",
    "employee_id": "uuid | null",
    "input_hash": "sha256 of input payload",  # not the payload itself
    "status": "running | completed | failed | escalated",
    "result_summary": "short text",
    "tokens_used": 1240,
    "duration_ms": 890,
    "created_at": "timestamp"
}
```

### Retry policy
- Max 3 retries with exponential backoff (1s, 4s, 16s)
- On 3rd failure: set status=failed, escalate to HR human, send alert email

### Model selection
- All agents use `claude-sonnet-4-5` — do not use Haiku (insufficient for HR tasks) or Opus (cost)
- Max tokens: 2048 for structured output agents (FELIX, LENA, ARIA, PETRA, PLEX)
- Max tokens: 1024 for conversational agents (HERA, NOVA)

### Structured output
For non-conversational agents, always end the system prompt with:
```
Always respond with valid JSON matching the output schema exactly.
Do not include any text outside the JSON object.
```

Then parse with `result = json.loads(response.content[0].text)`.

### Testing each agent
Each agent needs a test file at `ai-agents/tests/test_{agent}.py` with:
1. Happy path — valid input, expected output structure
2. Policy violation — claim over limit, insufficient leave balance
3. Escalation — verify human escalation fires correctly
4. Failure — Claude API timeout, verify graceful fallback
