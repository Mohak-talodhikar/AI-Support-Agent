"""Week 2 Demo: Run 5 realistic customer tickets through the LangGraph workflow.

Setup before running:
    1. pip install -r requirements.txt
    2. Copy .env.example to .env and add your OpenRouter API key
    3. python week2_demo.py
"""

import json
from app.graph import support_graph

SAMPLE_TICKETS = [
    # 1. Safe auto-reply: order status lookup
    "Hi, can you share the tracking number for my keyboard order ORD-1003?",
    # 2. Safe auto-reply: eligible refund under $100
    "Hello, I'd like a refund for my earbuds ORD-1001. They were delivered recently and unused.",
    # 3. Escalate: refund OVER $100 ($149.00)
    "I want a full refund for my ProDock USB-C Hub, order ORD-1002.",
    # 4. Escalate: past 30-day window (warranty check)
    "My adapter ORD-1004 stopped working completely. Can I get a refund?",
    # 5. Escalate: angry billing dispute
    "I was charged TWICE for my order!! Fix this now or I'm filing a chargeback with my bank!",
]


def main() -> None:
    for idx, ticket in enumerate(SAMPLE_TICKETS, start=1):
        print("\n" + "=" * 70)
        print(f"TICKET #{idx}: {ticket}")
        print("=" * 70)

        result = support_graph.invoke({"ticket_text": ticket})

        print("\n[1] Classification:")
        print(json.dumps(result["classification"], indent=2))

        print(f"\n[2] Route Decision: {result['route'].upper()}")
        if result["escalation_reasons"]:
            print("    Reasons:")
            for reason in result["escalation_reasons"]:
                print(f"    - {reason}")

        if result.get("human_summary"):
            print(f"\n[3] Internal Handoff Note (for human agent):\n    {result['human_summary']}")

        print(f"\n[4] Final Response Sent to Customer:\n    {result['final_response']}")


if __name__ == "__main__":
    main()
