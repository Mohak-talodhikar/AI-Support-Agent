"""LangGraph workflow connecting the 3 agents with conditional routing.

Flow:
    START -> classify -> resolve -> policy_check --(auto_reply)--> auto_reply -> END
                                                \\--(escalate)----> escalate   -> END
"""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from app.nodes import (
    auto_reply_node,
    classify_ticket_node,
    escalate_node,
    policy_check_node,
    resolve_ticket_node,
)
from app.state import SupportState


def route_after_policy(state: SupportState) -> str:
    """Conditional edge router: decide which final node runs next."""
    return state["route"]  # returns "auto_reply" or "escalate"


def build_support_graph():
    """Compile and return the runnable NovaGear LangGraph workflow."""
    builder = StateGraph(SupportState)

    # 1. Register every node (just Python functions!)
    builder.add_node("classify", classify_ticket_node)
    builder.add_node("resolve", resolve_ticket_node)
    builder.add_node("policy_check", policy_check_node)
    builder.add_node("auto_reply", auto_reply_node)
    builder.add_node("escalate", escalate_node)

    # 2. Connect straight edges (always run in this order)
    builder.add_edge(START, "classify")
    builder.add_edge("classify", "resolve")
    builder.add_edge("resolve", "policy_check")

    # 3. Connect conditional branch (runs ONE path based on policy_check output)
    builder.add_conditional_edges(
        "policy_check",
        route_after_policy,
        {
            "auto_reply": "auto_reply",
            "escalate": "escalate",
        },
    )

    # 4. Both branch nodes finish the workflow
    builder.add_edge("auto_reply", END)
    builder.add_edge("escalate", END)

    return builder.compile()


# Ready-to-import compiled graph
support_graph = build_support_graph()
