"""Shared LangGraph state and Pydantic validation schemas.

Why Pydantic + TypedDict:
- `TicketClassification` (Pydantic): validates untrusted LLM JSON so downstream
  code never crashes on missing/invalid fields.
- `SupportState` (TypedDict): the single shared dictionary passed from node to
  node in LangGraph. Every node reads what it needs and returns only the keys
  it updates.
"""

from __future__ import annotations

from typing import Literal, Optional, TypedDict
from pydantic import BaseModel, Field

IntentType = Literal[
    "order_status",
    "refund",
    "cancellation",
    "warranty",
    "billing_dispute",
    "general_question",
]
UrgencyType = Literal["low", "medium", "high"]
SentimentType = Literal["positive", "neutral", "frustrated", "angry"]
RouteType = Literal["auto_reply", "escalate"]


class TicketClassification(BaseModel):
    """Structured output produced by the Classifier Agent."""

    intent: IntentType = Field(description="Primary reason the customer contacted support.")
    urgency: UrgencyType = Field(description="How urgent the ticket is.")
    sentiment: SentimentType = Field(description="Detected emotional tone of the customer.")
    order_id: Optional[str] = Field(
        default=None,
        description="Order ID like ORD-1001 if mentioned in the ticket, else null.",
    )
    summary: str = Field(description="One-sentence summary of the customer's issue.")


class SupportState(TypedDict, total=False):
    """Shared state flowing through the NovaGear LangGraph workflow."""

    # Input
    ticket_text: str

    # Filled by Classifier Node
    classification: dict

    # Filled by Resolver Node
    order_result: Optional[dict]
    refund_result: Optional[dict]
    retrieved_docs: list[dict]
    draft_reply: str

    # Filled by Policy / Escalation Node
    route: RouteType
    escalation_reasons: list[str]
    human_summary: Optional[str]

    # Filled by final formatting node
    final_response: str
