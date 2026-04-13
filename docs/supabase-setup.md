# Supabase Setup Guide

Run all SQL in the Supabase SQL editor in this exact order before running Django migrations.

## Step 1 — Enable extensions

```sql
-- pgvector for HERA's knowledge base
CREATE EXTENSION IF NOT EXISTS vector;

-- UUID generation
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
```

## Step 2 — Enable RLS on all tables (run AFTER Django migrations)

```sql
-- Run this after: python manage.py migrate

ALTER TABLE employees ENABLE ROW LEVEL SECURITY;
ALTER TABLE leave_requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE leave_balances ENABLE ROW LEVEL SECURITY;
ALTER TABLE expense_claims ENABLE ROW LEVEL SECURITY;
ALTER TABLE expense_reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE availability_slots ENABLE ROW LEVEL SECURITY;
ALTER TABLE shift_assignments ENABLE ROW LEVEL SECURITY;
ALTER TABLE performance_reviews ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_logs ENABLE ROW LEVEL SECURITY;
```

## Step 3 — RLS policies

### employees table
```sql
-- Employees can view their own record
CREATE POLICY "employee_view_self" ON employees
  FOR SELECT USING (auth.uid()::text = supabase_uid::text);

-- HR managers and admins can view all employees
CREATE POLICY "hr_view_all_employees" ON employees
  FOR SELECT USING (
    EXISTS (
      SELECT 1 FROM employees e
      WHERE e.supabase_uid = auth.uid()
      AND e.role IN ('hr_manager', 'hr_admin')
      AND e.deleted_at IS NULL
    )
  );

-- Only HR admin can insert/update employees
CREATE POLICY "hr_admin_manage_employees" ON employees
  FOR ALL USING (
    EXISTS (
      SELECT 1 FROM employees e
      WHERE e.supabase_uid = auth.uid()
      AND e.role = 'hr_admin'
      AND e.deleted_at IS NULL
    )
  );
```

### leave_requests table
```sql
-- Employees see only their own leave requests
CREATE POLICY "employee_own_leave" ON leave_requests
  FOR SELECT USING (
    employee_id IN (
      SELECT id FROM employees WHERE supabase_uid = auth.uid()
    )
  );

-- Employees can insert/update their own (draft only)
CREATE POLICY "employee_manage_own_leave" ON leave_requests
  FOR INSERT WITH CHECK (
    employee_id IN (
      SELECT id FROM employees WHERE supabase_uid = auth.uid()
    )
  );

-- Managers see their team's requests
CREATE POLICY "manager_view_team_leave" ON leave_requests
  FOR SELECT USING (
    employee_id IN (
      SELECT id FROM employees
      WHERE manager_id IN (
        SELECT id FROM employees WHERE supabase_uid = auth.uid()
      )
    )
  );

-- HR sees all
CREATE POLICY "hr_view_all_leave" ON leave_requests
  FOR ALL USING (
    EXISTS (
      SELECT 1 FROM employees
      WHERE supabase_uid = auth.uid()
      AND role IN ('hr_manager', 'hr_admin')
    )
  );
```

### expense_claims table
```sql
-- Self
CREATE POLICY "employee_own_expenses" ON expense_claims
  FOR SELECT USING (
    employee_id IN (SELECT id FROM employees WHERE supabase_uid = auth.uid())
  );

CREATE POLICY "employee_insert_expense" ON expense_claims
  FOR INSERT WITH CHECK (
    employee_id IN (SELECT id FROM employees WHERE supabase_uid = auth.uid())
  );

-- HR
CREATE POLICY "hr_all_expenses" ON expense_claims
  FOR ALL USING (
    EXISTS (SELECT 1 FROM employees WHERE supabase_uid = auth.uid() AND role IN ('hr_manager', 'hr_admin'))
  );

-- Managers see team
CREATE POLICY "manager_team_expenses" ON expense_claims
  FOR SELECT USING (
    employee_id IN (
      SELECT id FROM employees WHERE manager_id IN (
        SELECT id FROM employees WHERE supabase_uid = auth.uid()
      )
    )
  );
```

### availability_slots table
```sql
-- Self read/write
CREATE POLICY "employee_own_slots" ON availability_slots
  FOR ALL USING (
    employee_id IN (SELECT id FROM employees WHERE supabase_uid = auth.uid())
  );

-- All authenticated employees can READ team slots (for planning visibility)
CREATE POLICY "team_view_slots" ON availability_slots
  FOR SELECT USING (auth.role() = 'authenticated');
```

### agent_logs table
```sql
-- HR admin and HR manager only
CREATE POLICY "hr_view_agent_logs" ON agent_logs
  FOR SELECT USING (
    EXISTS (SELECT 1 FROM employees WHERE supabase_uid = auth.uid() AND role IN ('hr_manager', 'hr_admin'))
  );

-- Service role can write (FastAPI uses service role key)
-- No INSERT policy needed — service role bypasses RLS
```

## Step 4 — HERA knowledge base (pgvector)

```sql
CREATE TABLE knowledge_chunks (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  content TEXT NOT NULL,
  embedding VECTOR(1536),          -- text-embedding-3-small dimension
  source_document VARCHAR(200),    -- e.g. "hr-policy-2026.pdf"
  chunk_index INTEGER,
  metadata JSONB DEFAULT '{}',
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- IVFFlat index for fast similarity search (tune lists= after loading data)
CREATE INDEX ON knowledge_chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 50);

-- RLS: all authenticated employees can query (HERA uses this)
ALTER TABLE knowledge_chunks ENABLE ROW LEVEL SECURITY;

CREATE POLICY "authenticated_read_knowledge" ON knowledge_chunks
  FOR SELECT USING (auth.role() = 'authenticated');
```

### Similarity search function (used by HERA)
```sql
CREATE OR REPLACE FUNCTION search_knowledge(
  query_embedding VECTOR(1536),
  match_threshold FLOAT DEFAULT 0.75,
  match_count INT DEFAULT 5
)
RETURNS TABLE(id UUID, content TEXT, source_document TEXT, similarity FLOAT)
LANGUAGE plpgsql AS $$
BEGIN
  RETURN QUERY
  SELECT
    kc.id,
    kc.content,
    kc.source_document,
    1 - (kc.embedding <=> query_embedding) AS similarity
  FROM knowledge_chunks kc
  WHERE 1 - (kc.embedding <=> query_embedding) > match_threshold
  ORDER BY kc.embedding <=> query_embedding
  LIMIT match_count;
END;
$$;
```

## Step 5 — Storage buckets

Create these in Supabase Dashboard → Storage:

| Bucket name | Public? | Notes |
|---|---|---|
| `employee-documents` | No | Contracts, ID copies. RLS via signed URLs |
| `cv-uploads` | No | Candidate CVs for ARIA. HR only |
| `expense-receipts` | No | Receipt photos for FELIX. Self + HR |
| `company-assets` | Yes | Logos, policy PDFs. Public read |

## Step 6 — Realtime (enable for these tables)

In Supabase Dashboard → Database → Replication, enable for:
- `leave_requests` — so leave status updates push to frontend
- `availability_slots` — live planning calendar updates
- `expense_claims` — expense status notifications
- `agent_logs` — agent status dashboard

## Step 7 — Auth providers (Google + Microsoft)

In Supabase Dashboard → Authentication → Providers:

1. **Google**: Enable, add Client ID + Secret from Google Cloud Console
   - Authorised redirect URI: `https://your-project.supabase.co/auth/v1/callback`

2. **Microsoft**: Enable, add Client ID + Secret from Azure AD
   - Same redirect URI

Both providers give you SSO with the company's Google Workspace or Microsoft 365 — employees log in with their company account, no extra password needed.
