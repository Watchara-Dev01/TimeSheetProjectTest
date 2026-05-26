"""Simplified Coordinator API — for local dev without full dependencies.

Only includes the Calendar Live endpoint + health checks.
Run: python services/coordinator/run_simple.py
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="TimeCanvas Coordinator (Dev)", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}


# Import and register calendar live router
from services.coordinator.api.calendar_live import router as calendar_router
app.include_router(calendar_router)

# Import and register clickup live router
from services.coordinator.api.clickup_live import router as clickup_router
app.include_router(clickup_router)

# Import and register DB-backed drafts router
from services.coordinator.api.drafts_db import router as drafts_db_router
app.include_router(drafts_db_router)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
