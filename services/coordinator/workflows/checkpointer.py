"""PostgreSQL checkpointer setup for LangGraph state persistence.

Writes after every node execution (R-2 mitigation).
Rehydrates from RDS on pod restart.
"""

from __future__ import annotations

import os
from typing import Any


def get_checkpointer() -> Any:
    """Create a LangGraph PostgreSQL checkpointer.

    Uses the same DATABASE_URL as the Coordinator service.
    """
    try:
        from langgraph.checkpoint.postgres import PostgresSaver

        database_url = os.getenv(
            "DATABASE_URL",
            "postgresql://timecanvas:localdev@localhost:5432/timecanvas",
        )

        # Convert async URL to sync for checkpointer if needed
        sync_url = database_url.replace("+asyncpg", "")

        return PostgresSaver.from_conn_string(sync_url)

    except ImportError:
        # Fallback: no checkpointer in dev without langgraph-checkpoint-postgres
        return None
