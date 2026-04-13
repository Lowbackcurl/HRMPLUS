# HRM+ Platform — Claude Code Master Instructions

## Project overview

You are building **HRM+**, a full-stack AI-powered Human Resource Management platform for a company of ~150 employees. The system uses Django as the core backend, FastAPI as the AI agent service, Supabase as the database, and Next.js as the frontend. Seven AI agents powered by the Claude API automate the bulk of HR workload.

Always read this file fully before making any changes. When in doubt, ask rather than assume.

---

## Tech stack (locked — do not deviate)

| Layer | Technology |
|---|---|
| Frontend | Next.js 14 (App Router) + TypeScript + Tailwind CSS + shadcn/ui |
| Core backend | Django 5.x + Django REST Framework + SimpleJWT |
| AI agent service | FastAPI 0.110+ (async) |
| Database | Supabase (PostgreSQL 15 + pgvector + Auth + Realtime + Storage) |
| Background jobs | Celery 5 + Redis |
| AI model | Anthropic Claude (claude-sonnet-4-5) via official SDK |
| Auth | Supabase Auth (Google OAuth + Microsoft OAuth + Magic Link) |
| Deployment | Railway (separate services: Django, FastAPI, Celery worker, Redis) |
| Email | Resend |
| Payroll bridge | Nmbrs API (primary) / AFAS (fallback) |

---

## Repository structure

```
hrm-platform/
├── CLAUDE.md                  ← YOU ARE HERE — read first always
├── AGENTS.md                  ← AI agent specs — read before touching ai-agents/
├── docker-compose.yml         ← Local dev environment
├── .env.example               ← All required env vars documented
│
├── backend/                   ← Django core service (port 8000)
│   ├── config/
│   │   ├── settings/
│   │   │   ├── base.py        ← Shared settings
│   │   │   ├── local.py       ← Local dev overrides
│   │   │   └── production.py  ← Production (Railway)
│   │   ├── urls.py            ← Root URL config
│   │   ├── celery.py          ← Celery app definition
│   │   └── wsgi.py
│   ├── apps/
│   │   ├── employees/         ← Core employee records, org chart, onboarding
│   │   ├── leave/             ← Leave types, requests, balances, policies
│   │   ├── performance/       ← Review cycles, OKRs, 360 feedback
│   │   ├── recruitment/       ← Jobs, applications, ATS pipeline stages
│   │   ├── payroll/           ← Payroll records, Nmbrs/AFAS bridge
│   │   ├── planning/          ← Availability slots, shift templates, assignments
│   │   ├── expenses/          ← Claims, categories, receipts, monthly export
│   │   └── notifications/     ← Email + in-app notification engine
│   └── shared/                ← Base models, permissions, utils, mixins
│
├── ai-agents/                 ← FastAPI AI service (port 8001)
│   ├── main.py                ← FastAPI app, all routers registered
│   ├── agents/
│   │   ├── aria.py            ← CV screening & candidate ranking
│   │   ├── lena.py            ← Leave policy & auto-approval
│   │   ├── petra.py           ← Performance review generation
│   │   ├── nova.py            ← Onboarding journey guide
│   │   ├── hera.py            ← Employee HR chatbot (RAG)
│   │   ├── plex.py            ← Planning & scheduling optimizer
│   │   └── felix.py           ← Expense auditor & receipt OCR
│   ├── core/
│   │   ├── claude_client.py   ← Anthropic SDK wrapper, retry logic
│   │   ├── supabase_client.py ← Supabase client for agent data access
│   │   ├── prompts/           ← System prompt files per agent (.md files)
│   │   └── tools/             ← Tool definitions for Claude tool use
│   └── tests/
│
├── frontend/                  ← Next.js app (port 3000)
│   ├── app/
│   │   ├── (hr-admin)/        ← Route group: HR manager views
│   │   ├── (employee)/        ← Route group: employee self-service
│   │   └── api/               ← Next.js API routes (BFF layer)
│   ├── components/
│   │   ├── ui/                ← shadcn/ui base components
│   │   └── hrm/               ← Domain-specific HRM components
│   └── lib/
│       ├── supabase.ts        ← Supabase browser + server clients
│       └── api.ts             ← Django/FastAPI client with auth headers
│
└── docs/                      ← Architecture decisions, API specs
```

---

## Build order — follow this exactly

Build in this sequence. Do NOT skip steps or build out of order — each step depends on the previous.

### Phase 1 — Foundation
1. Supabase project setup + RLS policies (see `docs/supabase-setup.md`)
2. Django base settings + Supabase DB connection
3. `shared/` base models (TimestampedModel, SoftDeleteModel, BaseManager)
4. `apps/employees/` models + serializers + views + tests
5. Django Auth setup (JWT + Supabase Auth verification middleware)
6. Django Admin customisation (branding, list displays for all models)

### Phase 2 — Core HR modules
7. `apps/leave/` — full CRUD + policy engine + Celery tasks
8. `apps/recruitment/` — jobs + applications + pipeline stage transitions
9. `apps/performance/` — review cycles + OKR tracking
10. `apps/planning/` — availability slots + shift templates + team grid endpoint
11. `apps/expenses/` — claims + receipt upload + approval workflow + payroll export
12. `apps/payroll/` — Nmbrs API bridge + monthly export

### Phase 3 — AI agent service
13. FastAPI scaffold + health endpoint
14. `core/claude_client.py` — base Claude wrapper
15. FELIX first (clearest I/O: receipt in → structured data + audit out)
16. LENA second (leave auto-approval — high ROI, simple tools)
17. ARIA (CV screening — needs recruitment app complete)
18. NOVA, PETRA, HERA, PLEX in that order

### Phase 4 — Frontend
19. Next.js scaffold + Supabase auth flow (Google/Microsoft OAuth)
20. Layout shell (sidebar + topbar matching HRM+ brand)
21. HR Admin dashboard (stats, agent status, planning grid, HERA chat)
22. Employee self-service portal
23. Each module page in order: Leave → Planning → Expenses → Recruitment → Performance

### Phase 5 — Integration & deployment
24. Celery beat scheduled tasks (weekly PLEX report, monthly expense export)
25. Supabase Realtime subscriptions (leave approvals, planning updates)
26. Railway deployment config (Procfile per service, env vars)
27. End-to-end tests for critical paths

---

## Django conventions

### Model structure
Every app model MUST inherit from `shared.models.TimestampedModel`:

```python
# shared/models.py — already created, do not modify base class
class TimestampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        abstract = True
```

For records that should be soft-deleted (employees, contracts), also inherit `SoftDeleteModel`.

### API structure
Every app exposes its API under `/api/v1/{app-name}/`. Example:
- `GET /api/v1/employees/` — list
- `POST /api/v1/employees/` — create
- `GET /api/v1/employees/{id}/` — detail
- `PATCH /api/v1/employees/{id}/` — partial update
- Custom actions use `@action` decorator on ViewSets

### Permissions
Use the custom permission classes in `shared/permissions.py`:
- `IsHRManager` — full access to all employee data
- `IsTeamLead` — access to their team's data only
- `IsSelfOrHRManager` — employee sees own data, HR sees all
- `IsHRAdmin` — superuser-level, payroll + system settings

### Serializers
Always create two serializers per model:
- `{Model}ListSerializer` — minimal fields for list views (performance)
- `{Model}DetailSerializer` — full fields including nested relations

### Celery tasks
All Celery tasks go in `apps/{app}/tasks.py`. Use `shared_task` decorator. Name tasks as `{app}.{action}` e.g. `leave.send_approval_notification`.

---

## FastAPI conventions

### Agent endpoint pattern
Every agent exposes a single POST endpoint:

```
POST /agents/{agent-name}/run
Body: { "trigger": "...", "payload": {...}, "context": {...} }
Response: { "status": "...", "result": {...}, "actions_taken": [...] }
```

### Tool use pattern
Every Claude tool call MUST:
1. Define tools in `core/tools/{agent_name}_tools.py`
2. Handle tool results in a `process_tool_call()` function
3. Log every tool invocation to Supabase `agent_logs` table
4. Return structured JSON always (never plain text for machine-consumed endpoints)

### Error handling
Wrap every Claude API call in try/except. On failure:
- Log the error to `agent_logs` with `status=failed`
- Return a graceful fallback response
- Never let an agent failure block the HR workflow — it escalates to human

---

## Supabase conventions

### Row-Level Security — mandatory on ALL tables
Every table MUST have RLS enabled with these base policies:

```sql
-- Employees see only their own row
CREATE POLICY "employee_self" ON {table}
  FOR SELECT USING (auth.uid() = employee_id);

-- HR Managers see all rows
CREATE POLICY "hr_manager_all" ON {table}
  FOR ALL USING (
    EXISTS (
      SELECT 1 FROM employees
      WHERE id = auth.uid()
      AND role IN ('hr_manager', 'hr_admin')
    )
  );
```

Always define RLS policies in `docs/supabase-setup.md` before creating the Django model.

### Storage buckets
- `employee-documents` — contracts, ID copies (private, RLS enforced)
- `cv-uploads` — candidate CVs for ARIA (private, HR only)
- `expense-receipts` — receipt images for FELIX (private, self + HR)
- `company-assets` — logos, policy PDFs (public read)

### pgvector for HERA
HERA's knowledge base uses the `pgvector` extension. The `knowledge_chunks` table stores embeddings. Always use `text-embedding-3-small` via the OpenAI API (or Supabase's built-in embedding) for consistency. Chunk size: 512 tokens, 50-token overlap.

---

## Frontend conventions

### Brand / design system
The HRM+ visual design uses the Habeo+ brand colors:
```css
--plum: #5C0F3A          /* Primary background */
--plum-dark: #3D0826     /* Sidebar, recessed surfaces */
--plum-mid: #7A1650      /* Hover states */
--plum-light: #9B2068    /* Subtle accents */
--orange: #E8611A        /* Primary CTA, active states */
--orange-light: #F07840  /* Hover on orange */
```
Fonts: Syne (headings/numbers) + DM Sans (body). Import from Google Fonts.

### Component structure
- All shadcn/ui components live in `components/ui/` — do not modify these
- All HRM-specific components go in `components/hrm/`
- Name components as `{Domain}{Component}.tsx` e.g. `LeaveRequestCard.tsx`
- Every component gets a matching `.stories.tsx` file if it's reusable

### Data fetching
- Server Components fetch from Django directly using `lib/api.ts`
- Client Components that need realtime use Supabase Realtime subscriptions
- Use React Query (`@tanstack/react-query`) for client-side data fetching + caching
- Never fetch from Django directly in client components — always go through Next.js API routes

### Forms
Use `react-hook-form` + `zod` for all forms. Define Zod schemas in `lib/schemas/{module}.ts`.

---

## Environment variables

All required variables are documented in `.env.example`. The key ones:

```
# Django
DJANGO_SECRET_KEY=
DJANGO_DEBUG=False
ALLOWED_HOSTS=

# Supabase
SUPABASE_URL=
SUPABASE_ANON_KEY=
SUPABASE_SERVICE_ROLE_KEY=
DATABASE_URL=  # Supabase PostgreSQL connection string (transaction mode)

# AI
ANTHROPIC_API_KEY=

# Redis / Celery
REDIS_URL=

# Email
RESEND_API_KEY=

# Payroll
NMBRS_API_KEY=
NMBRS_DOMAIN=

# Frontend (Next.js public vars)
NEXT_PUBLIC_SUPABASE_URL=
NEXT_PUBLIC_SUPABASE_ANON_KEY=
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_AGENT_URL=http://localhost:8001
```

---

## Testing requirements

- Django: `pytest-django` + `factory_boy` for fixtures. Min 80% coverage on models and views.
- FastAPI: `pytest` + `httpx` for async tests. Every agent endpoint must have a test.
- Frontend: `vitest` + `@testing-library/react`. Test all form submissions and API interactions.

Run tests before every commit:
```bash
cd backend && python -m pytest
cd ai-agents && python -m pytest
cd frontend && npm test
```

---

## Common mistakes to avoid

1. **Never hardcode employee IDs or UUIDs** — always use `request.user` or JWT claims
2. **Never skip RLS** — every new table needs policies before the model is used
3. **Never call the Claude API synchronously in Django** — always trigger via Celery task → FastAPI webhook
4. **Never store sensitive data in Next.js API routes** — only the service role key lives in Django/FastAPI
5. **Never use Django sessions** — JWT only, stateless
6. **Always soft-delete employees** — never hard delete (legal/audit requirement for HR data)
7. **Always version your API** — all endpoints under `/api/v1/`
8. **Receipt images from FELIX must be deleted from memory after processing** — never log base64 image data

---

## Agent communication pattern

Django does NOT call FastAPI directly from request handlers. The flow is always:

```
User action → Django view → Celery task (async) → HTTP POST to FastAPI agent → 
Agent runs + writes result to Supabase → Django reads result via Supabase → 
Realtime pushes update to frontend
```

This means:
- Django views are never blocked by AI processing
- Agent failures never break the user-facing workflow
- Every agent action is logged and auditable

---

## Key files to read before each phase

| Phase | Read these files first |
|---|---|
| Phase 1 | `CLAUDE.md`, `docs/supabase-setup.md`, `shared/models.py` |
| Phase 2 | `apps/employees/models.py`, `shared/permissions.py` |
| Phase 3 | `AGENTS.md`, `core/claude_client.py`, `core/tools/` |
| Phase 4 | `CLAUDE.md` (brand section), `lib/supabase.ts`, `lib/api.ts` |
| Phase 5 | `backend/config/celery.py`, `docs/deployment.md` |
