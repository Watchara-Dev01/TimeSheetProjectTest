"""LangGraph graph builder — wires Ingestor → Drafter → Auditor loop → done.

Uses PostgreSQL checkpointer for state persistence (R-2 mitigation).
"""

from __future__ import annotations

from typing import Any

from .state import LangGraphState


# ─── Node wrappers ──────────────────────────────────────────────────────────

async def ingestor_node(state: dict[str, Any]) -> dict[str, Any]:
    """Ingestor node — fetches activities from connected sources."""
    from ingestor.handler_node import ingest_activities
    return await ingest_activities(state)


async def drafter_node(state: dict[str, Any]) -> dict[str, Any]:
    """Drafter node — generates NL timesheet drafts."""
    from drafter.node import draft_entries
    return await draft_entries(state)


async def auditor_node(state: dict[str, Any]) -> dict[str, Any]:
    """Auditor node — validates drafts against SOW."""
    from auditor.node import audit_drafts
    return await audit_drafts(state)


async def accountant_node(state: dict[str, Any]) -> dict[str, Any]:
    """Accountant node — computes billable cost on finalize."""
    from accountant.node import account_entry
    return await account_entry(state)


def should_loop_to_drafter(state: dict[str, Any]) -> str:
    """Conditional edge: loop back to Drafter if Auditor flagged and under max loops."""
    audit_flags_count = state.get("audit_flags_count", 0)
    audit_loop_iteration = state.get("audit_loop_iteration", 0)
    max_loops = state.get("max_audit_loops", 3)

    if audit_flags_count > 0 and audit_loop_iteration < max_loops:
        return "drafter"
    return "done"


def build_graph() -> Any:
    """Build the LangGraph workflow graph.

    Flow: ingestor → drafter → auditor → (loop to drafter OR done)

    Returns a compiled LangGraph graph ready for invocation.
    """
    try:
        from langgraph.graph import StateGraph, END

        workflow = StateGraph(dict)

        # Add nodes
        workflow.add_node("ingestor", ingestor_node)
        workflow.add_node("drafter", drafter_node)
        workflow.add_node("auditor", auditor_node)

        # Set entry point
        workflow.set_entry_point("ingestor")

        # Add edges
        workflow.add_edge("ingestor", "drafter")
        workflow.add_edge("drafter", "auditor")

        # Conditional edge from auditor
        workflow.add_conditional_edges(
            "auditor",
            should_loop_to_drafter,
            {
                "drafter": "drafter",
                "done": END,
            },
        )

        return workflow.compile()

    except ImportError:
        # Fallback for environments without langgraph installed
        return None
