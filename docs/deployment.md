# HRM+ Railway Deployment Guide

## Overview

HRM+ runs as five separate Railway services from the same monorepo:

| Service | Root directory | Config file | Port |
|---|---|---|---|
| `hrm-django` | `backend/` | `railway.json` | `$PORT` |
| `hrm-celery-worker` | `backend/` | `railway.celery-worker.json` | — |
| `hrm-celery-beat` | `backend/` | `railway.celery-beat.json` | — |
| `hrm-agents` | `ai-agents/` | `railway.json` | `$PORT` |
| `hrm-frontend` | `frontend/` | `railway.json` | `$PORT` |

Redis and PostgreSQL are managed via Railway plugins (Redis plugin + Supabase external).

---

## Service setup

### 1. Create the Railway project

```bash
railway login
railway init  # creates project from root
```

### 2. Add services from the Railway dashboard

For each service listed above:
1. **New Service → GitHub Repo** → select the repo
2. Set **Root Directory** (e.g. `backend`)
3. Set **Config File** to the relevant `railway.json` (e.g. `railway.celery-worker.json` for the worker)
4. Add environment variables (see below)

### 3. Add plugins

- **Redis**: Add a Redis plugin — `REDIS_URL` is injected automatically
- **Database**: Use Supabase external connection string (see `DATABASE_URL` below)

---

## Environment variables per service

### Django web + Celery services (shared)

```
DJANGO_SETTINGS_MODULE=config.settings.production
DJANGO_SECRET_KEY=<generate with: python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())">
ALLOWED_HOSTS=<your-railway-domain>.up.railway.app,<custom-domain>
DEBUG=False

# Supabase
SUPABASE_URL=https://<project-ref>.supabase.co
SUPABASE_ANON_KEY=<anon-key>
SUPABASE_SERVICE_ROLE_KEY=<service-role-key>
DATABASE_URL=postgresql://postgres.<project-ref>:<password>@aws-0-eu-central-1.pooler.supabase.com:6543/postgres?pgbouncer=true

# Celery (Redis injected automatically by Railway plugin)
REDIS_URL=${{Redis.REDIS_URL}}

# Email
RESEND_API_KEY=re_<key>

# Payroll
NMBRS_API_KEY=<nmbrs-api-key>
NMBRS_DOMAIN=<company>.nmbrs.nl

# AI agent service (internal Railway URL)
AGENT_SERVICE_URL=${{hrm-agents.RAILWAY_PRIVATE_DOMAIN}}:8001
AGENT_SERVICE_SECRET=<generate a random 32-char string>
```

### AI agents service

```
ANTHROPIC_API_KEY=sk-ant-<key>
AGENT_SERVICE_SECRET=<same value as Django's AGENT_SERVICE_SECRET>

# Supabase
SUPABASE_URL=https://<project-ref>.supabase.co
SUPABASE_SERVICE_ROLE_KEY=<service-role-key>

# Storage
SUPABASE_STORAGE_BUCKET_RECEIPTS=expense-receipts
SUPABASE_STORAGE_BUCKET_CVS=cv-uploads
```

### Frontend (Next.js)

```
NEXT_PUBLIC_SUPABASE_URL=https://<project-ref>.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=<anon-key>
NEXT_PUBLIC_API_URL=https://<hrm-django-domain>.up.railway.app
NEXT_PUBLIC_AGENT_URL=https://<hrm-agents-domain>.up.railway.app
```

---

## Next.js standalone output

The frontend `Dockerfile` uses `output: "standalone"` mode. Add this to `next.config.js` if not present:

```js
/** @type {import('next').NextConfig} */
const nextConfig = {
  output: "standalone",
};
module.exports = nextConfig;
```

---

## Database migrations

Run migrations as a Railway **one-off command** before the first deploy, or as a release command:

```bash
# In Railway dashboard → Django service → Settings → Deploy → Release Command:
python manage.py migrate --settings=config.settings.production
```

---

## Health checks

| Service | Endpoint |
|---|---|
| Django | `GET /api/v1/health/` → `{"status": "ok"}` |
| AI agents | `GET /health` → `{"status": "healthy", "agents": [...]}` |
| Frontend | `GET /` → HTTP 200 |

---

## Celery beat notes

- Only **one** `celery-beat` replica must run at a time — Railway's `numReplicas: 1` enforces this
- Uses `django_celery_beat.schedulers:DatabaseScheduler` so schedules survive restarts
- Run `python manage.py migrate` before starting beat (the `django_celery_beat` tables must exist)
- Beat schedule is also configurable via Django Admin → Periodic Tasks

---

## Scaling

- **Django web**: increase `--workers` in gunicorn or scale replicas in Railway
- **Celery worker**: scale replicas (each gets tasks from the same Redis queue)
- **Celery beat**: always exactly 1 replica
- **AI agents**: 1 worker is sufficient; FastAPI is async — increase `--workers` for heavy load
