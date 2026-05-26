"""
Download product datasheets from Gauging & Automation website,
with curated fallback URLs for principals.
"""

from __future__ import annotations

import hashlib
import logging
import re
import time
from html import unescape
from pathlib import Path
from urllib.parse import urljoin, urlparse, unquote

import httpx
import yaml
from bs4 import BeautifulSoup

from app.core.config import PROJECT_ROOT, Settings

logger = logging.getLogger(__name__)

USER_AGENT = (
    "GA-ProposalSystem-DatasheetHarvester/1.0 "
    "(internal distributor tool; contact gauging.com.sg)"
)


class DatasheetHarvester:
    """Discover and download PDF datasheets."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.datasheets_dir = Path(settings.datasheets_dir)
        self.datasheets_dir.mkdir(parents=True, exist_ok=True)
        # Keep all downloaded documents in the same canonical datasheet folder.
        # RAG deduplicates companion .pdf/.txt files and prefers extracted text.
        self.raw_dir = self.datasheets_dir
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.config = self._load_config()
        self._client = httpx.Client(
            timeout=60.0,
            follow_redirects=True,
            headers={"User-Agent": USER_AGENT},
        )

    def _load_config(self) -> dict:
        path = PROJECT_ROOT / "config" / "datasheet_sources.yaml"
        if not path.exists():
            return {}
        with path.open(encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    def close(self) -> None:
        self._client.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    # ------------------------------------------------------------------ discovery
    def discover_urls(self) -> list[dict]:
        """Return list of {url, source, brand_hint}."""
        found: dict[str, dict] = {}

        def add(url: str, source: str, brand_hint: str = "") -> None:
            url = self._normalize_url(url)
            if not url or not self._is_pdf_url(url):
                return
            if url not in found:
                found[url] = {"url": url, "source": source, "brand_hint": brand_hint}

        for url in self.config.get("seed_urls", []):
            add(url, "seed_config")
        logger.info("Loaded %s seed/index PDF URLs before crawl", len(found))

        index_path = PROJECT_ROOT / "gauging-datasheets" / "00_INDEX_Brands_and_Categories.md"
        if not index_path.exists():
            index_path = self.datasheets_dir / "00_INDEX_Brands_and_Categories.md"
        if index_path.exists():
            text = index_path.read_text(encoding="utf-8", errors="ignore")
            for url in re.findall(r"https?://[^\s\)>\"]+\.pdf[^\s\)>\"]*", text, re.I):
                add(url, "index_markdown")
        logger.info("Loaded %s PDF URLs after reading index markdown", len(found))

        ga = self.config.get("gauging", {})
        base = ga.get("base_url", "https://www.gauging.com.sg").rstrip("/")
        crawl_seen_html: set[str] = set()
        for start in ga.get("crawl_start_pages", []):
            logger.info("Starting crawl: %s", start)
            for url in self._crawl_gauging_site(
                start,
                base_url=base,
                max_pages=ga.get("max_pages"),
                max_depth=ga.get("max_depth", 2),
                prefixes=ga.get("pdf_path_prefixes", ["/weblinks/", "/attachment_files/"]),
                delay=ga.get("request_delay_seconds", 0.5),
                visited_html=crawl_seen_html,
            ):
                add(url, "gauging_crawl")
            logger.info(
                "Finished crawl start page: %s; total crawled pages=%s; total PDFs=%s",
                start,
                len(crawl_seen_html),
                len(found),
            )

        logger.info("Discovery complete: %s unique PDF URLs", len(found))
        return list(found.values())

    def _crawl_gauging_site(
        self,
        start_url: str,
        *,
        base_url: str,
        max_pages: int | None,
        max_depth: int,
        prefixes: list[str],
        delay: float,
        visited_html: set[str] | None = None,
    ) -> list[str]:
        """BFS crawl same-host pages; collect PDF links under known GA paths."""
        parsed_base = urlparse(base_url)
        if visited_html is None:
            visited_html = set()
        queue: list[tuple[str, int]] = [(start_url, 0)]
        queued_html: set[str] = {self._normalize_page_url(start_url)}
        pdf_urls: list[str] = []
        start_visited_count = len(visited_html)
        logger.info(
            "Crawl config for %s: max_depth=%s, max_pages=%s",
            start_url,
            max_depth,
            max_pages or "none",
        )

        while queue and (not max_pages or len(visited_html) < max_pages):
            url, depth = queue.pop(0)
            url = self._normalize_page_url(url)
            if url in visited_html:
                continue
            visited_html.add(url)
            if len(visited_html) % 100 == 0:
                logger.info(
                    "Crawled %s pages; queued %s; found %s PDFs",
                    len(visited_html),
                    len(queue),
                    len(pdf_urls),
                )

            try:
                time.sleep(delay)
                resp = self._client.get(url)
                resp.raise_for_status()
            except Exception as exc:
                logger.debug("Skip crawl %s: %s", url, exc)
                continue

            ctype = resp.headers.get("content-type", "")
            if "pdf" in ctype.lower() or url.lower().endswith(".pdf"):
                if any(p in urlparse(url).path for p in prefixes) or "/weblinks/" in url:
                    pdf_urls.append(url)
                continue

            soup = BeautifulSoup(resp.text, "html.parser")
            for tag in soup.find_all("a", href=True):
                href = unescape(tag["href"].strip())
                if not href or href.startswith("#") or href.startswith("mailto:"):
                    continue
                full = self._normalize_page_url(urljoin(url, href))
                parsed = urlparse(full)

                if parsed.netloc and parsed.netloc != parsed_base.netloc:
                    continue

                if self._is_pdf_url(full):
                    if any(p in parsed.path for p in prefixes) or "/weblinks/" in full:
                        pdf_urls.append(self._normalize_url(full))
                    continue

                if depth < max_depth and full not in visited_html and full not in queued_html:
                    if self._is_crawlable_page_url(full):
                        queued_html.add(full)
                        queue.append((full, depth + 1))

        logger.info(
            "Crawl completed for %s: visited +%s pages; found %s PDFs in this branch",
            start_url,
            len(visited_html) - start_visited_count,
            len(dict.fromkeys(pdf_urls)),
        )
        return list(dict.fromkeys(pdf_urls))

    def principal_fallback_urls(self, product_codes: list[str] | None = None) -> list[dict]:
        """
        Return principal portal hints + any known_pdfs from config.
        Does not spider principal sites (unreliable / ToS).
        """
        results = []
        principals = self.config.get("principals", {})
        codes = product_codes or []

        for key, info in principals.items():
            for pdf in info.get("known_pdfs", []):
                results.append(
                    {
                        "url": pdf,
                        "source": f"principal:{key}",
                        "brand_hint": key,
                    }
                )
            if not info.get("known_pdfs"):
                results.append(
                    {
                        "url": None,
                        "source": f"principal_portal:{key}",
                        "brand_hint": key,
                        "portal_url": info.get("portal_url", ""),
                        "note": "No auto-download — add direct PDF URLs to config/datasheet_sources.yaml known_pdfs",
                    }
                )
        return results

    # ------------------------------------------------------------------ download
    def download_all(
        self,
        *,
        extract_text: bool = True,
        skip_existing: bool = True,
    ) -> dict:
        """Discover GA URLs, download PDFs, optionally extract .txt for RAG."""
        urls = self.discover_urls()
        logger.info(
            "Download phase: %s PDF URLs; output folder=%s; extract_text=%s",
            len(urls),
            self.raw_dir,
            extract_text,
        )
        results = {
            "discovered": len(urls),
            "downloaded": [],
            "skipped": [],
            "failed": [],
            "principal_hints": self.principal_fallback_urls(),
        }

        ga = self.config.get("gauging", {})
        delay = ga.get("request_delay_seconds", 0.5)

        total = len(urls)
        for idx, item in enumerate(urls, start=1):
            url = item["url"]
            try:
                time.sleep(delay)
                outcome = self._download_one(url, extract_text=extract_text, skip_existing=skip_existing)
                bucket = "skipped" if outcome.get("skipped") else "downloaded"
                results[bucket].append({**item, **outcome})
                logger.info(
                    "PDF %s/%s %s: %s",
                    idx,
                    total,
                    bucket,
                    Path(outcome.get("pdf_path", url)).name,
                )
            except Exception as exc:
                logger.warning("Download failed %s: %s", url, exc)
                results["failed"].append({"url": url, "error": str(exc)})

        logger.info(
            "Download complete: downloaded=%s skipped=%s failed=%s",
            len(results["downloaded"]),
            len(results["skipped"]),
            len(results["failed"]),
        )

        return results

    def _download_one(
        self,
        url: str,
        *,
        extract_text: bool,
        skip_existing: bool,
    ) -> dict:
        filename = self._safe_filename(url)
        pdf_path = self.raw_dir / filename

        if skip_existing and pdf_path.exists() and pdf_path.stat().st_size > 1000:
            txt_path = self._companion_txt_path(pdf_path)
            return {
                "pdf_path": str(pdf_path),
                "txt_path": str(txt_path) if txt_path.exists() else None,
                "skipped": True,
            }

        resp = self._client.get(url)
        resp.raise_for_status()
        if "pdf" not in resp.headers.get("content-type", "").lower() and not url.lower().endswith(".pdf"):
            raise ValueError(f"Not a PDF: {resp.headers.get('content-type')}")

        pdf_path.write_bytes(resp.content)
        txt_path = None
        if extract_text:
            txt_path = self._extract_pdf_text(pdf_path)

        return {
            "pdf_path": str(pdf_path),
            "txt_path": str(txt_path) if txt_path else None,
            "bytes": len(resp.content),
            "skipped": False,
        }

    def _extract_pdf_text(self, pdf_path: Path) -> Path | None:
        try:
            from pypdf import PdfReader

            reader = PdfReader(str(pdf_path))
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
            if len(text.strip()) < 50:
                return None
            txt_path = self._companion_txt_path(pdf_path)
            header = f"# {pdf_path.stem}\n\nSource: {pdf_path.name}\n\n"
            txt_path.write_text(header + text, encoding="utf-8")
            # Also copy to datasheets root for RAG (flat naming)
            rag_path = self.datasheets_dir / f"{pdf_path.stem}.txt"
            if not rag_path.exists():
                rag_path.write_text(header + text, encoding="utf-8")
            return txt_path
        except Exception as exc:
            logger.warning("Text extract failed %s: %s", pdf_path, exc)
            return None

    @staticmethod
    def _companion_txt_path(pdf_path: Path) -> Path:
        return pdf_path.with_suffix(".txt")

    @staticmethod
    def _safe_filename(url: str) -> str:
        path = unquote(urlparse(url).path)
        name = Path(path).name or "document.pdf"
        name = re.sub(r'[<>:"/\\|?*]', "_", name)
        if not name.lower().endswith(".pdf"):
            name += ".pdf"
        if len(name) < 8:
            digest = hashlib.md5(url.encode()).hexdigest()[:8]
            name = f"doc_{digest}.pdf"
        return name

    @staticmethod
    def _normalize_url(url: str) -> str:
        url = unescape(url.strip())
        url = url.replace("&amp;", "&")
        return url

    @staticmethod
    def _normalize_page_url(url: str) -> str:
        url = DatasheetHarvester._normalize_url(url)
        parsed = urlparse(url)
        # Fragments do not change the document; keeping queries is important
        # for product/brand pages such as product.php?id=...
        return parsed._replace(fragment="").geturl()

    @staticmethod
    def _is_pdf_url(url: str) -> bool:
        lower = url.lower().split("?")[0]
        return lower.endswith(".pdf") or ".pdf" in lower

    @staticmethod
    def _is_crawlable_page_url(url: str) -> bool:
        path = urlparse(url).path.lower()
        static_extensions = (
            ".jpg",
            ".jpeg",
            ".png",
            ".gif",
            ".webp",
            ".svg",
            ".ico",
            ".css",
            ".js",
            ".zip",
            ".rar",
            ".doc",
            ".docx",
            ".xls",
            ".xlsx",
            ".ppt",
            ".pptx",
            ".mp4",
            ".mov",
        )
        return not path.endswith(static_extensions)
