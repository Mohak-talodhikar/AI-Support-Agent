"""Mock REST tools and lightweight policy search for NovaGear support agent.

Week 1 intentionally uses only Python's standard library (zero heavy installs,
zero disk space for local models).
"""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
ORDERS_FILE = BASE_DIR / "data" / "orders.json"
HELP_DOCS_DIR = BASE_DIR / "data" / "help_docs"

RETURN_WINDOW_DAYS = 30
AUTO_REFUND_LIMIT_USD = 100.0

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "for",
    "from", "how", "i", "if", "in", "is", "it", "my", "of", "on", "or",
    "the", "this", "to", "what", "when", "with", "you", "your",
}


def _load_orders() -> list[dict]:
    """Load mock orders from orders.json (simulates a REST API / database call)."""
    with ORDERS_FILE.open("r", encoding="utf-8") as f:
        return json.load(f)


def _tokenize(text: str) -> list[str]:
    """Lowercase alphanumeric tokens minus common stopwords."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [w for w in words if w not in STOPWORDS and len(w) > 1]


def get_order_status(order_id: str) -> dict:
    """Look up an order by ID (case-insensitive).

    Returns a structured dict mimicking a REST API response.
    """
    normalized_id = order_id.strip().upper()
    for order in _load_orders():
        if order["order_id"].upper() == normalized_id:
            return {"found": True, "order": order}

    return {
        "found": False,
        "error": f"No order found with ID '{normalized_id}'.",
    }


def check_refund_eligibility(order_id: str, today: date | None = None) -> dict:
    """Check whether an order is eligible for a refund under NovaGear policy.

    Accepts `today` so results are deterministic and easy to unit test in Week 3.
    """
    lookup = get_order_status(order_id)
    if not lookup["found"]:
        return {
            "order_id": order_id.strip().upper(),
            "eligible": False,
            "requires_human_approval": False,
            "reason": lookup["error"],
        }

    order = lookup["order"]
    current_date = today or date.today()

    if order["refunded"]:
        return {
            "order_id": order["order_id"],
            "eligible": False,
            "requires_human_approval": False,
            "reason": "This order has already been refunded.",
        }

    if order["status"] == "cancelled":
        return {
            "order_id": order["order_id"],
            "eligible": False,
            "requires_human_approval": False,
            "reason": "This order was already cancelled.",
        }

    if order["status"] != "delivered" or not order["delivered_date"]:
        return {
            "order_id": order["order_id"],
            "eligible": False,
            "requires_human_approval": False,
            "reason": (
                f"Order status is '{order['status']}'. "
                "Refunds require delivery first (processing orders can be cancelled instead)."
            ),
        }

    delivered_date = date.fromisoformat(order["delivered_date"])
    days_since_delivery = (current_date - delivered_date).days

    if days_since_delivery > RETURN_WINDOW_DAYS:
        return {
            "order_id": order["order_id"],
            "eligible": False,
            "requires_human_approval": True,
            "days_since_delivery": days_since_delivery,
            "reason": (
                f"Delivered {days_since_delivery} days ago, which is past the "
                f"{RETURN_WINDOW_DAYS}-day return window. Escalate if defective (1-year warranty)."
            ),
        }

    if order["amount_usd"] > AUTO_REFUND_LIMIT_USD:
        return {
            "order_id": order["order_id"],
            "eligible": True,
            "requires_human_approval": True,
            "amount_usd": order["amount_usd"],
            "days_since_delivery": days_since_delivery,
            "reason": (
                f"Within {RETURN_WINDOW_DAYS}-day window, but amount "
                f"(${order['amount_usd']:.2f}) exceeds the ${AUTO_REFUND_LIMIT_USD:.0f} "
                "auto-refund limit. Human approval required."
            ),
        }

    return {
        "order_id": order["order_id"],
        "eligible": True,
        "requires_human_approval": False,
        "amount_usd": order["amount_usd"],
        "days_since_delivery": days_since_delivery,
        "reason": (
            f"Delivered {days_since_delivery} days ago and under "
            f"${AUTO_REFUND_LIMIT_USD:.0f}. Eligible for automatic refund."
        ),
    }


def search_help_docs(query: str, top_k: int = 2) -> list[dict]:
    """Search markdown help docs by splitting on `##` headings and scoring keyword overlap.

    Lightweight stand-in for RAG retrieval in Week 1 — zero external packages needed.
    """
    query_tokens = set(_tokenize(query))
    if not query_tokens:
        return []

    scored_chunks: list[dict] = []

    for doc_path in sorted(HELP_DOCS_DIR.glob("*.md")):
        content = doc_path.read_text(encoding="utf-8")
        sections = re.split(r"(?m)^##\s+", content)
        doc_title = sections[0].strip().lstrip("# ").strip()

        for section in sections[1:]:
            lines = section.strip().splitlines()
            heading = lines[0].strip() if lines else ""
            body = "\n".join(lines[1:]).strip()
            combined_text = f"{doc_title} {heading} {body}"

            chunk_tokens = set(_tokenize(combined_text))
            heading_tokens = set(_tokenize(f"{doc_title} {heading}"))

            # Give heading matches slightly higher weight than body matches
            overlap = query_tokens & chunk_tokens
            heading_overlap = query_tokens & heading_tokens
            score = len(overlap) + 0.5 * len(heading_overlap)

            if score > 0:
                scored_chunks.append({
                    "source": doc_path.name,
                    "section": heading,
                    "score": round(score, 2),
                    "content": body,
                })

    scored_chunks.sort(key=lambda c: c["score"], reverse=True)
    return scored_chunks[:top_k]
