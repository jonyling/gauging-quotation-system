"""
Datasheet Harvest Agent — discover and download PDFs from Gauging website.

Principal sites are not fully spidered (varied portals, login, robots).
Use config/datasheet_sources.yaml to add direct principal PDF URLs.
"""

from __future__ import annotations

from typing import Any

import logging

from agents.base import BaseAgent
from app.services.datasheet_harvester import DatasheetHarvester

logger = logging.getLogger(__name__)


class DatasheetHarvestAgent(BaseAgent):
    name = "datasheet_harvest"
    system_prompt = """You help maintain a distributor datasheet library.
Summarize harvest results: how many PDFs found, downloaded, skipped, failed,
and which principals still need manual PDF URLs in config."""

    def run(self, context: dict[str, Any]) -> dict[str, Any]:
        extract_text = context.get("extract_text", True)
        skip_existing = context.get("skip_existing", True)
        reindex_after = context.get("reindex_after", False)

        with DatasheetHarvester(self.settings) as harvester:
            report = harvester.download_all(
                extract_text=extract_text,
                skip_existing=skip_existing,
            )

        summary_lines = [
            f"Discovered {report['discovered']} PDF URLs on Gauging site / index.",
            f"Downloaded: {len(report['downloaded'])}",
            f"Skipped (already present): {len(report['skipped'])}",
            f"Failed: {len(report['failed'])}",
        ]
        portals = [h for h in report.get("principal_hints", []) if h.get("portal_url")]
        if portals:
            summary_lines.append(
                f"Principal portals ({len(portals)}) need curated PDF URLs in "
                "config/datasheet_sources.yaml — auto-spider not enabled."
            )

        if self.llm.available:
            narrative = self._llm_text(
                "Summarize this harvest report for an engineer in 3 bullet points:\n"
                + str(report)[:4000]
            )
        else:
            narrative = "\n".join(f"- {line}" for line in summary_lines)

        reindex_chunks = 0
        reindex_error = None
        if reindex_after:
            try:
                from app.services.rag import RAGService

                rag = RAGService(self.settings)
                reindex_chunks = rag.build_index(force=True)
            except Exception as exc:
                reindex_error = str(exc)
                logger.warning("RAG reindex after harvest failed: %s", exc)

        return {
            "harvest_report": report,
            "harvest_summary": narrative,
            "metadata": {
                **context.get("metadata", {}),
                "harvest_reindex_chunks": reindex_chunks,
                "harvest_reindex_error": reindex_error,
            },
        }
