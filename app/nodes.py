"""The 3 AI Agent nodes (+ 2 final routing nodes) for the NovaGear workflow.

Each node takes `state: SupportState` and returns a partial dict with only the
keys it updates. LangGraph merges that dict back into the shared state.
"""

from __future__ import annotations

import json
import re
from typing import Optional

from app.llm import get_llm
from app.state import SupportState, TicketClassification
from app.tools import (
    check_refund_eligibility,
    get_order_status,
    search_help_docs,
)

ORDER_ID_PATTERN = re.compile(r"\bORD-\d{4}\b", re.IGNORECASE)


def _strip_code_fences(text: str) -> str:
    """Remove ```json ... ``` wrappers if a model adds markdown fences."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _extract_order_id(ticket_text: str, llm_order_id: Optional[str]) -> Optional[str]:
    """Trust regex match as a deterministic fallback if the LLM misses the ID."""
    if llm_order_id:
        return llm_order_id.strip().upper()
    match = ORDER_ID_PATTERN.search(ticket_text)
    return match.group(0).upper() if match else None


# ---------------------------------------------------------------------------
# Node 1: Classifier Agent
# ---------------------------------------------------------------------------
def classify_ticket_node(state: SupportState) -> dict:
    """Classify intent, urgency, sentiment, and extract order_id as valid JSON."""
    llm = get_llm(temperature=0.0)
    ticket_text = state["ticket_text"]

    system_prompt = (
        "You are a customer support triage classifier for NovaGear (a tech accessories store). "
        "Respond with ONLY valid JSON matching these exact keys:\n"
        '{\n'
        '  "intent": "order_status" | "refund" | "cancellation" | "warranty" | "billing_dispute" | "general_question",\n'
        '  "urgency": "low" | "medium" | "high",\n'
        '  "sentiment": "positive" | "neutral" | "frustrated" | "angry",\n'
        '  "order_id": "ORD-XXXX" or null,\n'
        '  "summary": "one short sentence"\n'
        '}\n'
        "Rules:\n"
        "- Chargebacks, double charges, or fraud claims -> intent='billing_dispute', urgency='high'.\n"
        "- Do not include any text outside the JSON object."
    )

    response = llm.invoke(
        [
            ("system", system_prompt),
            ("human", f"Customer ticket:\n{ticket_text}"),
        ]
    )

    raw_json = _strip_code_fences(str(response.content))
    try:
        parsed = json.loads(raw_json)
        classification = TicketClassification.model_validate(parsed)
    except Exception:
        # Safe fallback so a quirky free-model format never crashes the pipeline.
        classification = TicketClassification(
            intent="general_question",
            urgency="medium",
            sentiment="neutral",
            order_id=_extract_order_id(ticket_text, None),
            summary="Could not strictly parse ticket; defaulted to manual review.",
        )

    # Double-check order_id with deterministic regex
    normalized_id = _extract_order_id(ticket_text, classification.order_id)
    data = classification.model_dump()
    data["order_id"] = normalized_id

    return {"classification": data}


# ---------------------------------------------------------------------------
# Node 2: Resolver Agent (calls Week 1 tools + drafts grounded reply)
# ---------------------------------------------------------------------------
def resolve_ticket_node(state: SupportState) -> dict:
    """Gather real data from Week 1 tools and draft a policy-grounded reply."""
    ticket_text = state["ticket_text"]
    classification = state["classification"]
    intent = classification["intent"]
    order_id = classification.get("order_id")

    order_result: Optional[dict] = None
    refund_result: Optional[dict] = None

    # Call deterministic mock REST tools when an order ID is present
    if order_id:
        order_result = get_order_status(order_id)
        if intent in {"refund", "warranty"}:
            refund_result = check_refund_eligibility(order_id)

    # Call lightweight RAG keyword search over markdown help docs
    retrieved_docs = search_help_docs(ticket_text, top_k=2)

    docs_text = "\n\n".join(
        f"[{d['source']} | {d['section']}]\n{d['content']}" for d in retrieved_docs
    ) or "No matching policy document found."

    context_block = (
        f"Ticket Classification: {json.dumps(classification)}\n\n"
        f"Order Lookup Tool Result: {json.dumps(order_result)}\n\n"
        f"Refund Eligibility Tool Result: {json.dumps(refund_result)}\n\n"
        f"Relevant Help Docs:\n{docs_text}"
    )

    llm = get_llm(temperature=0.2)
    system_prompt = (
        "You are a helpful, concise customer support agent for NovaGear. "
        "Write a polite reply grounded ONLY in the tool results and help docs provided. "
        "Strict rules:\n"
        "- NEVER invent tracking numbers, delivery dates, or order details.\n"
        "- NEVER promise an automatic refund if refund_result says requires_human_approval=true or eligible=false.\n"
        "- If the order was not found, politely ask the customer to double-check their order ID.\n"
        "- Keep the reply short (3-5 sentences) and mention the policy source name if relevant."
    )

    response = llm.invoke(
        [
            ("system", system_prompt),
            ("human", f"Customer ticket:\n{ticket_text}\n\nVerified Context:\n{context_block}"),
        ]
    )

    return {
        "order_result": order_result,
        "refund_result": refund_result,
        "retrieved_docs": retrieved_docs,
        "draft_reply": str(response.content).strip(),
    }


# ---------------------------------------------------------------------------
# Node 3: Policy / Escalation Guardrail Agent
# ---------------------------------------------------------------------------
def policy_check_node(state: SupportState) -> dict:
    """Enforce deterministic safety guardrails before sending any reply.

    Why Python checks first:
    An LLM should NEVER have unchecked authority to approve refunds > $100
    or handle angry billing disputes on its own.
    """
    classification = state["classification"]
    order_result = state.get("order_result")
    refund_result = state.get("refund_result")

    reasons: list[str] = []

    if classification["intent"] == "billing_dispute":
        reasons.append("Billing dispute / chargeback requires a human billing specialist.")

    if classification["sentiment"] == "angry":
        reasons.append("Angry customer sentiment requires empathetic human handling.")

    if classification["urgency"] == "high" and "Billing dispute" not in " ".join(reasons):
        reasons.append("High urgency ticket flagged for human review.")

    if refund_result and refund_result.get("requires_human_approval"):
        reasons.append(f"Refund policy guardrail: {refund_result['reason']}")

    if (
        classification["intent"] in {"order_status", "refund", "cancellation", "warranty"}
        and order_result is not None
        and not order_result.get("found")
    ):
        reasons.append("Order ID was not found in the database; verify manually if needed.")

    route = "escalate" if reasons else "auto_reply"

    human_summary: Optional[str] = None
    if route == "escalate":
        llm = get_llm(temperature=0.0)
        summary_response = llm.invoke(
            [
                (
                    "system",
                    "Write a crisp 2-sentence internal handoff note for a human support specialist. "
                    "State what the customer wants, the order ID (if any), and why it was escalated.",
                ),
                (
                    "human",
                    f"Ticket: {state['ticket_text']}\n"
                    f"Classification: {json.dumps(classification)}\n"
                    f"Escalation reasons: {json.dumps(reasons)}",
                ),
            ]
        )
        human_summary = str(summary_response.content).strip()

    return {
        "route": route,
        "escalation_reasons": reasons,
        "human_summary": human_summary,
    }


# ---------------------------------------------------------------------------
# Final Routing Nodes (called based on Policy Node decision)
# ---------------------------------------------------------------------------
def auto_reply_node(state: SupportState) -> dict:
    """Approve the drafted reply to be sent directly to the customer."""
    return {"final_response": state["draft_reply"]}


def escalate_node(state: SupportState) -> dict:
    """Return a safe holding message instead of an unchecked auto-reply."""
    holding_message = (
        "Thank you for reaching out to NovaGear! I've escalated your request to a "
        "human support specialist who will review the details and follow up with you shortly."
    )
    return {"final_response": holding_message}
