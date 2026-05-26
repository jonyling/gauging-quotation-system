"""Datasheet harvest API."""

from fastapi import APIRouter, Depends

from agents.datasheet_harvest import DatasheetHarvestAgent
from app.core.config import Settings, get_settings
from app.core.dependencies import get_settings_dep
from app.services.datasheet_harvester import DatasheetHarvester
from app.services.llm import GrokClient
from app.services.rag import RAGService

router = APIRouter(prefix="/api/datasheets", tags=["datasheets"])


@router.get("/discover")
def discover_datasheet_urls(settings: Settings = Depends(get_settings_dep)):
    """List PDF URLs found on Gauging site + seeds (no download)."""
    with DatasheetHarvester(settings) as h:
        urls = h.discover_urls()
        principals = h.principal_fallback_urls()
    return {"count": len(urls), "urls": urls, "principal_hints": principals}


@router.post("/harvest")
def harvest_datasheets(
    extract_text: bool = True,
    skip_existing: bool = True,
    reindex: bool = True,
    settings: Settings = Depends(get_settings_dep),
):
    """
    Download datasheets from Gauging website into data/datasheets/downloaded_pdf/.
    Extracts .txt for RAG when extract_text=true. Rebuilds vector index when reindex=true.
    """
    agent = DatasheetHarvestAgent(settings, GrokClient(settings))
    result = agent.run(
        {
            "extract_text": extract_text,
            "skip_existing": skip_existing,
            "reindex_after": reindex,
        }
    )
    return result


@router.post("/reindex-only")
def reindex_only(settings: Settings = Depends(get_settings_dep)):
    rag = RAGService(settings)
    count = rag.build_index(force=True)
    return {"chunks_indexed": count}
