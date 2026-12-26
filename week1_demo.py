"""Week 1 Demo: Test all mock tools from the terminal (no LLM needed yet)."""

import json
from app.tools import (
    check_refund_eligibility,
    get_order_status,
    search_help_docs,
)


def print_header(title: str) -> None:
    print(f"\n{'=' * 60}")
    print(title)
    print("=" * 60)


def main() -> None:
    print_header("1. Lookup Existing Order (ORD-1003)")
    print(json.dumps(get_order_status("ORD-1003"), indent=2))

    print_header("2. Lookup Missing Order (ORD-9999)")
    print(json.dumps(get_order_status("ORD-9999"), indent=2))

    print_header("3. Refund Eligibility Checks")
    for oid in ["ORD-1001", "ORD-1002", "ORD-1004", "ORD-1006", "ORD-1005"]:
        result = check_refund_eligibility(oid)
        print(f"\n-> {oid}:")
        print(json.dumps(result, indent=2))

    print_header("4. Help Docs Search: 'refund over 100 dollars'")
    for chunk in search_help_docs("refund over 100 dollars", top_k=2):
        print(f"\n[{chunk['source']} | {chunk['section']} | score={chunk['score']}]")
        print(chunk["content"])

    print_header("5. Help Docs Search: 'tracking number delayed package'")
    for chunk in search_help_docs("tracking number delayed package", top_k=2):
        print(f"\n[{chunk['source']} | {chunk['section']} | score={chunk['score']}]")
        print(chunk["content"])


if __name__ == "__main__":
    main()
