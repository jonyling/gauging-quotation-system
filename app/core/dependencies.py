"""FastAPI dependency injection helpers."""

from functools import lru_cache

from app.core.config import Settings, get_settings
from app.services.pricing import PricingService
from app.services.rag import RAGService


@lru_cache
def get_rag_service() -> RAGService:
    settings = get_settings()
    return RAGService(settings)


@lru_cache
def get_pricing_service() -> PricingService:
    settings = get_settings()
    return PricingService(settings)


def get_settings_dep() -> Settings:
    return get_settings()
