"""TimeCanvas Coordinator API — entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from coordinator.observability import CorrelationIdMiddleware, configure_logging

# Configure structured logging on startup
configure_logging()

app = FastAPI(
    title="TimeCanvas Coordinator",
    description="Multi-agent orchestration API with HITL state machine",
    version="0.1.0",
)

# Middleware (order matters — outermost first)
app.add_middleware(CorrelationIdMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*", "X-Correlation-Id"],
    expose_headers=["X-Correlation-Id"],
)


# Register routers
from coordinator.api.drafts import router as drafts_router
from coordinator.api.ingestion import router as ingestion_router
from coordinator.api.stream import router as stream_router
from coordinator.api.audit_actions import router as audit_actions_router
from coordinator.api.approvals import router as approvals_router

app.include_router(drafts_router)
app.include_router(ingestion_router)
app.include_router(stream_router)
app.include_router(audit_actions_router)
app.include_router(approvals_router)

from coordinator.api.insights import router as insights_router
app.include_router(insights_router)

from coordinator.api.exports import router as exports_router
from coordinator.api.privacy import router as privacy_router
from coordinator.api.integrations import router as integrations_router
from coordinator.api.oauth_callback import router as oauth_callback_router
from coordinator.api.calendar_live import router as calendar_live_router
app.include_router(exports_router)
app.include_router(privacy_router)
app.include_router(integrations_router)
app.include_router(oauth_callback_router)
app.include_router(calendar_live_router)


@app.get("/healthz", tags=["infra"])
async def healthz() -> dict[str, str]:
    """Liveness probe."""
    return {"status": "ok"}


@app.get("/readyz", tags=["infra"])
async def readyz() -> dict[str, str]:
    """Readiness probe — checks DB connectivity."""
    # TODO: Add actual DB ping check
    return {"status": "ready"}
