"""Optional Hermes Agent (Nous Research) integration via OpenAI-compatible xAI."""

from __future__ import annotations

import logging
from typing import Any

from app.core.config import Settings

logger = logging.getLogger(__name__)


def hermes_available() -> bool:
    try:
        from run_agent import AIAgent  # type: ignore  # noqa: F401

        return True
    except ImportError:
        return False


def run_hermes_task(
    settings: Settings,
    task_prompt: str,
    *,
    system_prompt: str | None = None,
) -> str:
    """
    Run a single Hermes AIAgent turn when hermes-agent is installed.

    Uses xAI base_url and skips persistent memory for stateless API use.
    """
    if not settings.hermes_enabled or not settings.llm_available:
        return ""

    if not hermes_available():
        logger.info("Hermes not installed; using built-in agents")
        return ""

    try:
        from run_agent import AIAgent  # type: ignore

        agent = AIAgent(
            model=settings.hermes_model,
            api_key=settings.xai_api_key,
            base_url=settings.xai_base_url,
            max_iterations=settings.hermes_max_iterations,
            skip_memory=settings.hermes_skip_memory,
            skip_context_files=True,
            ephemeral_system_prompt=system_prompt or "",
        )
        result = agent.run(task_prompt)
        if isinstance(result, str):
            return result
        if isinstance(result, dict):
            return result.get("content", "") or str(result)
        return str(result)
    except Exception as exc:
        logger.warning("Hermes task failed: %s", exc)
        return ""
