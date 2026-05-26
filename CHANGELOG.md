# Changelog

## v1.1.0 — 2026-05-26

### Features
- เพิ่มปุ่ม Select All / Approve Selected ในหน้า Approvals พร้อม checkbox แต่ละรายการ
- แสดง ClickUp status (To Do, Doing, In Review, Done, etc.) บน task card
- รวมหน้า Connections เข้าไปใน Settings (tab Connections)
- หน้า Settings มี 3 tabs: Connections, Audit Log, System
- หน้า Analytics ดึงข้อมูลจาก DB จริง (entries ที่ confirm/approve แล้ว)
- หน้า Approvals ดึง entries จาก DB จริง + approve/reject persist ลง DB

### Improvements
- ปรับ UI เป็นแนว Task Flow / Project Management Dashboard
- Filter ClickUp tasks เฉพาะ [ZENN] Sprint project
- Confirm/Discard persist ลง PostgreSQL (ไม่หายเมื่อ reload)
- Audit log บันทึกทุก action (confirm, discard, approve, reject)

### Infrastructure
- PostgreSQL 16 รันบน Docker (persist data)
- API endpoints ใหม่: `/v1/db/drafts`, `/v1/db/entries`, `/v1/db/audit-logs`
- Rebuild Docker API ใน 2 วินาที (cached layers)

---

## v1.0.0 — 2026-05-26

### Features
- เชื่อมต่อ Google Calendar API ดึง events จริง
- เชื่อมต่อ ClickUp API ดึง tasks จริง
- Dashboard UI แสดง timesheet drafts จาก Calendar + ClickUp
- Confirm / Discard drafts
- Approvals page สำหรับ PM
- Insights page แสดง burn rate + team summary
- Connections page จัดการ OAuth integrations
- Learning Settings page
- Backend API รันบน Docker

### Infrastructure
- AWS CDK stacks (VPC, RDS, ECS, Cognito, CloudFront, EventBridge)
- GitHub Actions CI/CD workflows
- 14 SQLAlchemy models + HITL CHECK constraint
- LangGraph workflow (Ingestor → Drafter → Auditor → Accountant)
- SOW rules package (budget, category, period, anomalies)
- Monorepo structure (pnpm workspaces)
