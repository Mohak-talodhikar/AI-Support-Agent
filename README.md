# NovaGear AI Support Agent

A multi-agent **Customer Support Triage & Auto-Resolution System** built with Python and LangGraph.

> **Status:** Week 1 Complete — Mock data, help docs, and deterministic policy/retrieval tools are ready. Week 2 (LangGraph 3-agent workflow) is next.

## Project Roadmap

See [PLAN.md](PLAN.md) for the full 4-week build plan.

- **Week 1 (Done):** Mock order database, markdown help docs, deterministic refund rules (`$100` auto-refund cap), and keyword policy retrieval.
- **Week 2:** LangGraph 3-agent pipeline (Classifier → Resolver → Policy/Escalation) using a cloud LLM API.
- **Week 3:** FastAPI backend + `pytest` unit tests with mocked LLM calls.
- **Week 4:** 20-ticket evaluation suite, accuracy table, and Docker setup.

## Run Week 1 Demo

Requires Python 3.10+ (zero external packages needed for Week 1):

```bash
python week1_demo.py
```

## Structure

```text
support-agent/
├── app/
│   └── tools.py          # Mock order API, refund rules & policy search
├── data/
│   ├── orders.json       # Sample orders covering edge cases
│   └── help_docs/        # Markdown support policies
├── week1_demo.py         # Demo script for Week 1 tools
├── requirements.txt
└── PLAN.md
```
