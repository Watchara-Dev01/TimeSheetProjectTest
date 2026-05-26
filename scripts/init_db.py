"""Initialize database — create tables for TimeCanvas MVP.

Run: python scripts/init_db.py
"""

import psycopg2

DB_URL = "host=localhost port=5432 dbname=timecanvas user=timecanvas password=localdev"

TABLES_SQL = """
-- Users
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email TEXT UNIQUE NOT NULL,
    display_name TEXT NOT NULL,
    primary_role TEXT NOT NULL DEFAULT 'employee',
    privacy_mode_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    timezone TEXT NOT NULL DEFAULT 'Asia/Bangkok',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Projects
CREATE TABLE IF NOT EXISTS projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    client_name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Drafts (timesheet drafts from Calendar/ClickUp)
CREATE TABLE IF NOT EXISTS drafts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id),
    project_name TEXT NOT NULL,
    activity_date DATE NOT NULL,
    duration_minutes INT NOT NULL,
    description TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'manual',
    clickup_status TEXT,
    audit_status TEXT NOT NULL DEFAULT 'clean',
    status TEXT NOT NULL DEFAULT 'pending_review',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Entries (confirmed drafts awaiting PM approval)
CREATE TABLE IF NOT EXISTS entries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    draft_id UUID UNIQUE REFERENCES drafts(id),
    user_id UUID REFERENCES users(id),
    project_name TEXT NOT NULL,
    activity_date DATE NOT NULL,
    duration_minutes INT NOT NULL,
    description TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'confirmed',
    confirmed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    approved_at TIMESTAMPTZ,
    approved_by UUID REFERENCES users(id),
    rejected_reason TEXT,
    finalized_at TIMESTAMPTZ,
    CONSTRAINT ck_entries_status CHECK (
        status IN ('confirmed', 'approved', 'rejected', 'finalized')
    )
);

-- Audit Log (immutable)
CREATE TABLE IF NOT EXISTS audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    actor_id UUID,
    actor_kind TEXT NOT NULL DEFAULT 'user',
    event_type TEXT NOT NULL,
    target_kind TEXT NOT NULL,
    target_id UUID NOT NULL,
    previous_state JSONB,
    new_state JSONB
);

-- Insert default user
INSERT INTO users (email, display_name, primary_role)
VALUES ('watchara.geng.work@gmail.com', 'Watchara Sritonwong', 'employee')
ON CONFLICT (email) DO NOTHING;

-- Insert sample project
INSERT INTO projects (code, name, client_name)
VALUES ('ZENN', '[ZENN] Sprint', 'Brainergy')
ON CONFLICT (code) DO NOTHING;
"""

def main():
    print("Connecting to PostgreSQL...")
    conn = psycopg2.connect(DB_URL)
    conn.autocommit = True
    cur = conn.cursor()

    print("Creating tables...")
    cur.execute(TABLES_SQL)

    # Verify
    cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='public'")
    tables = [row[0] for row in cur.fetchall()]
    print(f"\nTables created: {', '.join(tables)}")

    cur.execute("SELECT email, primary_role FROM users")
    users = cur.fetchall()
    print(f"Users: {users}")

    cur.close()
    conn.close()
    print("\n✅ Database initialized!")


if __name__ == "__main__":
    main()
