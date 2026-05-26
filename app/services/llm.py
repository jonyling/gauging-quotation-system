"""xAI Grok client wrapper (OpenAI-compatible API)."""

from __future__ import annotations

import json
import logging
from typing import Any

from openai import OpenAI

from app.core.config import Settings

logger = logging.getLogger(__name__)


class GrokClient:
    """Thin wrapper around xAI's OpenAI-compatible chat completions."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self._client: OpenAI | None = None
        if settings.llm_available:
            self._client = OpenAI(
                api_key=settings.xai_api_key,
                base_url=settings.xai_base_url,
                timeout=25.0,
                max_retries=0,
            )

    @property
    def available(self) -> bool:
        return self._client is not None

    def chat(
        self,
        system: str,
        user: str,
        *,
        temperature: float = 0.3,
        json_mode: bool = False,
    ) -> str:
        if not self._client:
            return ""

        kwargs: dict[str, Any] = {
            "model": self.settings.xai_model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": temperature,
            "timeout": 25.0,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        try:
            response = self._client.chat.completions.create(**kwargs)
            return response.choices[0].message.content or ""
        except Exception as exc:
            logger.warning("Grok API call failed: %s", exc)
            return ""

    def chat_json(self, system: str, user: str) -> dict[str, Any]:
        text = self.chat(system, user, json_mode=True)
        if not text:
            return {}
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            logger.warning("Failed to parse JSON from LLM response")
            return {}
