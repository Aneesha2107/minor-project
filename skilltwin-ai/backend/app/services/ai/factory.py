"""Factory that resolves the configured AI provider with graceful fallback."""
from __future__ import annotations

import logging

from app.core.config import settings
from app.services.ai.base import AIProvider
from app.services.ai.mock import MockAIProvider

logger = logging.getLogger("skilltwin.ai")

_provider: AIProvider | None = None


def get_ai_provider() -> AIProvider:
    """Return the configured AI provider.

    Falls back to the deterministic mock provider if the configured provider
    cannot be initialised (e.g. missing key) so that no feature hard-fails.
    """
    global _provider
    if _provider is not None:
        return _provider

    if settings.ai_provider == "openai_compatible" and settings.ai_api_key:
        try:
            from app.services.ai.openai_compatible import OpenAICompatibleProvider

            _provider = OpenAICompatibleProvider()
            logger.info("AI provider: openai_compatible (%s)", settings.ai_model)
            return _provider
        except Exception as exc:  # pragma: no cover - defensive
            logger.warning("AI provider init failed, using mock: %s", exc)
    if settings.ai_provider != "mock":
        logger.warning("AI provider '%s' not usable, using deterministic mock", settings.ai_provider)
    _provider = MockAIProvider()
    return _provider


def reset_ai_provider() -> None:
    """Testing helper."""
    global _provider
    _provider = None
