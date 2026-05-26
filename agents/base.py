"""Base class for domain agents in the proposal pipeline."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.core.config import Settings
from app.services.llm import GrokClient


class BaseAgent(ABC):
    """Shared LLM + settings wiring for all agents."""

    name: str = "base"
    system_prompt: str = "You assist with industrial instrumentation quotations."

    def __init__(self, settings: Settings, llm: GrokClient | None = None):
        self.settings = settings
        self.llm = llm or GrokClient(settings)

    @abstractmethod
    def run(self, context: dict[str, Any]) -> dict[str, Any]:
        """Read context, return updates to merge into pipeline state."""

    def _llm_text(self, user_prompt: str) -> str:
        if not self.llm.available:
            return ""
        return self.llm.chat(self.system_prompt, user_prompt)

    def _llm_json(self, user_prompt: str) -> dict[str, Any]:
        if not self.llm.available:
            return {}
        return self.llm.chat_json(self.system_prompt, user_prompt)
