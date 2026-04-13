# HRM+ — AI-Powered HR Platform

Full-stack HRM platform with 7 AI agents, built for a company of ~150 employees.

## Stack
- **Frontend**: Next.js 14 + TypeScript + Tailwind + shadcn/ui
- **Backend**: Django 5 + DRF + Celery
- **AI agents**: FastAPI + Claude API (7 agents)
- **Database**: Supabase (PostgreSQL + pgvector + Auth + Realtime)
- **Queue**: Redis + Celery
- **Deployment**: Railway

## Before you start — read these files
1. `CLAUDE.md` — master build instructions, conventions, build order
2. `AGENTS.md` — all 7 AI agent specs
3. `docs/supabase-setup.md` — database setup with RLS policies

## Quickstart

### 1. Environment
```bash
cp .env.example .env
# Fill in SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, ANTHROPIC_API_KEY, DATABASE_URL
```

### 2. Supabase setup
Open `docs/supabase-setup.md` and run all SQL in the Supabase SQL editor.
Create the four Storage buckets listed in Step 5.
Enable Google + Microsoft OAuth in Auth → Providers.

### 3. Start local dev
```bash
docker-compose up
```
Services: Django :8000 · FastAPI :8001 · Next.js :3000 · Redis :6379

### 4. Django setup
```bash
cd backend
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

### 5. First test: FELIX
```bash
# Create an expense category in Django Admin
# Create an expense claim via the API
# Upload a receipt — watch FELIX fire via Celery
curl -X POST http://localhost:8001/agents/felix/run \
  -H "X-Agent-Secret: dev-secret-change-in-production" \
  -H "Content-Type: application/json" \
  -d '{"trigger":"claim_submitted","claim_id":"test-123","employee_id":"test-456","amount":45.50,"category_id":"cat-1","description":"Lunch meeting","date_incurred":"2026-04-10"}'
```

## Build order
Follow Phase 1 → 5 in `CLAUDE.md`. Do not skip steps.

## AI agents

| Agent | Domain | Auto-acts |
|---|---|---|
| FELIX | Expenses — OCR + audit | Yes (< €75 clean claims) |
| LENA | Leave — policy + approval | Yes (within policy) |
| ARIA | Recruitment — CV screening | No (produces shortlist) |
| PETRA | Performance — review drafts | No (drafts only) |
| NOVA | Onboarding — new hire guide | Yes (welcome + checklist) |
| HERA | Chatbot — employee Q&A | Yes (conversational) |
| PLEX | Planning — scheduling | Yes (draft assignments) |

## Deployment (Railway)
Each service deploys as a separate Railway service:
- `backend` → Django (Procfile: `web: gunicorn config.wsgi`)
- `ai-agents` → FastAPI (Procfile: `web: uvicorn main:app --host 0.0.0.0 --port $PORT`)
- `celery-worker` → same backend image (`worker: celery -A config worker`)
- `celery-beat` → same backend image (`beat: celery -A config beat`)
- Redis → Railway Redis plugin

All services share environment variables via Railway's shared variable groups.
