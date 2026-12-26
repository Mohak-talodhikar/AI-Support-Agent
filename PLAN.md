# NovaGear AI Support Agent — 4-Week Build Plan

**Goal:** Build a production-style Multi-Agent Customer Support Triage & Auto-Resolution system in Python to help crack your first AI / Python Backend job.

**Constraint:** Zero local LLM downloads (cloud API only — Gemini free tier, Groq free tier, or OpenAI).

---

## Architecture Overview

```mermaid
flowchart LR
    T[Customer Ticket] --> C[Classifier Agent]
    C --> R[Resolver Agent]
    R --> Tools["Mock Tools & Policy Search"]
    Tools --> R
    R --> P[Policy / Escalation Agent]
    P -->|Safe & Under $100| A[Auto-Reply to Customer]
    P -->|Over $100 / Risky / Angry| H[Escalate to Human + Summary]
```

---

## Week 1: Core Data & Mock Tools (Plain Python) ✅ Done
**Focus:** Build the business logic and fake data without any LLM or heavy libraries.

- [x] Create project folder structure in `E:\Personal\support-agent`
- [x] Create `data/orders.json` with 8 orders covering real edge cases
- [x] Create 4 markdown help docs in `data/help_docs/`:
  - `shipping_policy.md`
  - `returns_and_refunds.md`
  - `warranty_policy.md`
  - `account_and_billing.md`
- [x] Build `app/tools.py` using only Python standard library:
  - `get_order_status(order_id)`
  - `check_refund_eligibility(order_id, today=...)` (30-day rule + `$100` auto-refund limit)
  - `search_help_docs(query, top_k=2)` (keyword section search)
- [x] Run and verify `week1_demo.py`
- [ ] *Your practice:* Read `app/tools.py`, add 1 more order to `data/orders.json`, and re-run `python week1_demo.py`

**Interview takeaway:** *Put hard business rules (like refund limits) in deterministic Python code, not just inside an LLM prompt.*

---

## Week 2: LangGraph + The 3 Agents (Cloud LLM API)
**Focus:** Learn LangGraph basics and connect the 3-agent workflow.

- [ ] Choose a cloud LLM API (Gemini free tier / Groq free tier / OpenAI) and set up `.env` (never commit API keys!)
- [ ] Install lightweight packages (`langgraph`, `pydantic`, `python-dotenv`, + chosen LLM SDK)
- [ ] Create `app/state.py` — shared `SupportState` (`TypedDict`) + Pydantic output schemas (`TicketClassification`, `FinalResponse`)
- [ ] Create `app/nodes.py`:
  - **Classifier Node:** extracts `intent`, `urgency`, `sentiment`, and `order_id` as structured JSON
  - **Resolver Node:** calls `get_order_status`, `check_refund_eligibility`, and `search_help_docs`, then drafts a grounded reply with policy citations
  - **Policy / Escalation Node:** enforces guardrails (refund > `$100`, angry sentiment, billing disputes, or missing order) and decides `auto_reply` vs. `escalate` with a human summary
- [ ] Create `app/graph.py` — connect nodes and conditional edges using `StateGraph`
- [ ] Run `week2_demo.py` with 5–6 sample tickets and verify each route works

**Interview takeaway:** *Explain how shared state, structured outputs (Pydantic), and conditional routing prevent infinite loops and unsafe replies.*

---

## Week 3: FastAPI Backend + Automated Testing (`pytest`)
**Focus:** Turn the script into a real backend service with unit tests.

- [ ] Add `fastapi`, `uvicorn`, and `pytest` to `requirements.txt`
- [ ] Build `app/main.py` with endpoints:
  - `GET /health`
  - `POST /tickets/resolve` (returns reply, classification, tool results, escalation flag, and latency)
- [ ] Write `tests/test_tools.py` to test deterministic refund & order logic
- [ ] Write `tests/test_workflow.py` with mocked LLM calls so tests run fast and free:
  - Order over `$100` always escalates to human
  - Order not found never hallucinates tracking info
  - Already-refunded order is rejected politely
  - Billing dispute always escalates
- [ ] Confirm `pytest` passes all tests in under 2 seconds

**Interview takeaway:** *Show you can mock external LLM calls in CI tests and verify safety guardrails automatically.*

---

## Week 4: Evaluation, Docker & Interview Polish
**Focus:** Make the repo stand out immediately to hiring managers.

- [ ] Create `evals/tickets_dataset.json` with 20 realistic test tickets and expected routes
- [ ] Build `evals/eval_tickets.py` to measure:
  - Intent classification accuracy
  - Escalation precision/recall (critical: 0 missed high-value refunds)
  - Average latency per ticket
- [ ] Add a clean `Dockerfile` + `.env.example` + `.gitignore`
- [ ] Write a recruiter-ready `README.md`:
  - Problem statement & architecture diagram
  - Evaluation results table (real numbers!)
  - Sample API request/response JSON
  - Short demo GIF/video
- [ ] Practice explaining 3 key design decisions for interviews:
  1. Why LangGraph over a single giant prompt?
  2. Why deterministic Python rules for the `$100` refund cap?
  3. How you measured accuracy and handled failures without wasting API tokens?
