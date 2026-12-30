"""Cloud LLM factory using OpenRouter (OpenAI-compatible API).

Why this file exists:
- Keeps provider config in ONE place.
- Switching from OpenRouter to OpenAI, Groq, or DeepSeek later only requires
  changing `.env` (no changes to agents or graph code).
"""

from __future__ import annotations

import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openrouter/free"


def get_llm(temperature: float = 0.0) -> ChatOpenAI:
    """Create and return a configured ChatOpenAI client pointing at OpenRouter."""
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key or api_key == "your-openrouter-api-key-here":
        raise ValueError(
            "Missing OPENROUTER_API_KEY. Copy .env.example to .env and add your real key."
        )

    model = os.getenv("OPENROUTER_MODEL", DEFAULT_MODEL)

    return ChatOpenAI(
        model=model,
        api_key=api_key,
        base_url=OPENROUTER_BASE_URL,
        temperature=temperature,
        max_retries=2,
        timeout=30,
    )
