# TimeCanvas

AI-driven conversational timesheet platform.

## Quick Start

### Prerequisites

- Node.js 20.x
- pnpm 9.x
- Python 3.12
- Docker 25.x
- AWS CLI v2
- AWS CDK CLI 2.x

### Setup

```bash
# Install frontend + shared packages
pnpm install

# Backend services (per service)
cd services/coordinator
python -m venv .venv
. .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -e ".[dev]"

# Local DB
docker compose up -d postgres

# Run migrations
cd services/coordinator && alembic upgrade head

# Start dev
cd apps/canvas-web && pnpm dev          # http://localhost:3000
cd services/coordinator && uvicorn coordinator.main:app --reload --port 8000
```

## Architecture

- **Frontend**: Next.js 14+ (App Router)
- **Backend**: Python 3.12 + FastAPI + LangGraph
- **Database**: PostgreSQL 16 (RDS Multi-AZ)
- **AI/ML**: Amazon Bedrock (Claude Sonnet + Haiku)
- **Infra**: AWS CDK (ECS Fargate, Lambda, S3, Cognito, KMS)

## Project Structure

```
timecanvas/
├── apps/canvas-web/          # Next.js frontend
├── services/
│   ├── coordinator/          # FastAPI + LangGraph host
│   ├── ingestor/             # Calendar + ClickUp ingestion
│   ├── drafter/              # AI draft generation
│   ├── auditor/              # SOW validation
│   ├── accountant/           # Cost & profitability
│   ├── worker/               # Scheduled jobs
│   └── admin-django/         # Django Admin console
├── packages/
│   ├── contracts/            # Shared API schemas
│   └── sow-rules/           # Deterministic rule engine
├── infra/cdk/                # AWS CDK stacks
└── docs/runbooks/            # Operational runbooks
```
