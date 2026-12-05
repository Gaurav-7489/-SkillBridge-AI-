"""Optional LLM narrative feedback via any OpenAI-compatible endpoint.

Disabled unless LLM_BASE_URL / LLM_API_KEY / LLM_MODEL are set. The LLM only adds a short
narrative; it never changes the rubric scores, and failures are swallowed so the platform keeps
working offline.
"""
import logging

import httpx

from app.core.config import settings

log = logging.getLogger("skillbridge.llm")


def enabled() -> bool:
    return bool(settings.llm_base_url and settings.llm_api_key and settings.llm_model)


def narrative_feedback(role: str, summary: dict) -> str | None:
    if not enabled():
        return None
    prompt = (
        f"You are a supportive interview coach. A candidate practising for a {role} role got these automated "
        f"rubric results: overall {summary['overall_score']}/100, rubric averages {summary['rubric_averages']}, "
        f"weak topics {summary['recommended_topics']}. Write 3-4 encouraging, specific sentences of advice. "
        "Do not invent details about the candidate."
    )
    try:
        r = httpx.post(
            settings.llm_base_url.rstrip("/") + "/chat/completions",
            headers={"Authorization": f"Bearer {settings.llm_api_key}"},
            json={"model": settings.llm_model, "messages": [{"role": "user", "content": prompt}], "max_tokens": 250},
            timeout=20,
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"].strip()
    except Exception as e:
        log.warning("LLM feedback unavailable: %s", type(e).__name__)
        return None
