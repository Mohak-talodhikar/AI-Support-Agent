"""Interactive CLI: Type your own customer tickets without editing any code!

Run:
    python run_cli.py

Type `quit` or `exit` to stop.
"""

import json
from app.graph import support_graph


def handle_ticket(ticket_text: str) -> None:
    """Run one user-entered ticket through the LangGraph workflow."""
    result = support_graph.invoke({"ticket_text": ticket_text})

    print("\n" + "-" * 60)
    print("[1] Classification:")
    print(json.dumps(result["classification"], indent=2))

    print(f"\n[2] Route Decision: {result['route'].upper()}")
    if result["escalation_reasons"]:
        print("    Reasons:")
        for reason in result["escalation_reasons"]:
            print(f"    - {reason}")

    if result.get("human_summary"):
        print(f"\n[3] Internal Handoff Note:\n    {result['human_summary']}")

    print(f"\n[4] Final Response Sent to Customer:\n    {result['final_response']}")
    print("-" * 60)


def main() -> None:
    print("=" * 60)
    print("NovaGear Support Agent — Interactive Mode")
    print("Type a customer ticket and press Enter (type 'quit' to exit).")
    print("=" * 60)

    while True:
        try:
            ticket = input("\nTicket > ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nExiting.")
            break

        if not ticket:
            continue
        if ticket.lower() in {"quit", "exit"}:
            print("Goodbye!")
            break

        handle_ticket(ticket)


if __name__ == "__main__":
    main()
