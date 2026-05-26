"""
CLI: harvest datasheets from Gauging website.

  python scripts/harvest_datasheets.py
  python scripts/harvest_datasheets.py --discover-only
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

from app.core.config import get_settings
from app.services.datasheet_harvester import DatasheetHarvester
from agents.datasheet_harvest import DatasheetHarvestAgent
from app.services.llm import GrokClient
from app.services.rag import RAGService


def main():
    parser = argparse.ArgumentParser(description="Harvest GA datasheets")
    parser.add_argument("--discover-only", action="store_true", help="List URLs only")
    parser.add_argument("--no-extract", action="store_true", help="PDF only, no .txt")
    parser.add_argument("--force", action="store_true", help="Re-download existing files")
    parser.add_argument("--no-reindex", action="store_true", help="Skip RAG rebuild")
    args = parser.parse_args()
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
        datefmt="%H:%M:%S",
        force=True,
    )
    # Keep our harvest progress visible without printing every HTTP request.
    logging.getLogger("httpx").setLevel(logging.WARNING)

    settings = get_settings()

    if args.discover_only:
        with DatasheetHarvester(settings) as h:
            urls = h.discover_urls()
        print(json.dumps({"count": len(urls), "urls": urls}, indent=2))
        return

    agent = DatasheetHarvestAgent(settings, GrokClient(settings))
    out = agent.run(
        {
            "extract_text": not args.no_extract,
            "skip_existing": not args.force,
            "reindex_after": not args.no_reindex,
        }
    )
    summary = out.get("harvest_summary", "")
    try:
        print(summary)
    except UnicodeEncodeError:
        print(summary.encode("ascii", errors="replace").decode("ascii"))
    report = out.get("harvest_report", {})
    print(
        f"\nDownloaded: {len(report.get('downloaded', []))} | "
        f"Skipped: {len(report.get('skipped', []))} | "
        f"Failed: {len(report.get('failed', []))}"
    )
    if out.get("metadata", {}).get("harvest_reindex_chunks"):
        print(f"RAG chunks indexed: {out['metadata']['harvest_reindex_chunks']}")


if __name__ == "__main__":
    main()
