"""Polite, resumable async crawler & downloader for https://www.gauging.com.sg/home.

Safeguards:
  - Strict max_depth + repeated-segment trap protection (prevents infinite loops)
  - Polite concurrency (default 2) + per-request delay (default 0.35s) to avoid
    tripping host rate limits / firewalls
  - Incremental checkpoint saving to data/discovered_pdf_urls.json every 100 pages
  - Circuit-breaker abort on consecutive connection timeouts (respects host)
  - Validates PDF magic bytes (%PDF-) and extracts .txt companions for RAG

Usage:
  python scripts/crawl_ga_home_datasheets.py
  python scripts/crawl_ga_home_datasheets.py --download-only
  python scripts/crawl_ga_home_datasheets.py --concurrency 2 --delay 0.4 --max-depth 3
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import logging
import re
import sys
import time
from collections import Counter
from html import unescape
from pathlib import Path
from urllib.parse import quote, unquote, urljoin, urlparse

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("ga_crawler")
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

START_URLS = [
    "https://www.gauging.com.sg/home",
    "https://www.gauging.com.sg/page/site-map",
    "https://www.gauging.com.sg/brand.php",
    "https://www.gauging.com.sg/product.php",
]

DATASHEETS_DIR = ROOT / "data" / "datasheets"
DISCOVERED_PATH = ROOT / "data" / "discovered_pdf_urls.json"
REPORT_PATH = ROOT / "data" / "harvest_report_latest.json"

USER_AGENT = (
    "Mozilla/5.0 (compatible; GA-ProposalSystem-DatasheetHarvester/2.1; "
    "+https://www.gauging.com.sg/)"
)

STATIC_EXTS = (
    ".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".ico",
    ".css", ".js", ".zip", ".rar", ".doc", ".docx", ".xls",
    ".xlsx", ".ppt", ".pptx", ".mp4", ".mov", ".woff", ".woff2", ".ttf",
)

IGNORE_PDF_SUBSTRINGS = (
    "airdrie",
    "report_for_2005.pdf",
)

HREF_RE = re.compile(r"""href\s*=\s*["']([^"'#]+)["']""", re.I)
RAW_PDF_RE = re.compile(r"""["'](https?://[^"'\s<>]+\.pdf(?:\?[^"'\s<>]*)?)["']""", re.I)


def is_same_ga_domain(netloc: str) -> bool:
    host = netloc.lower().split(":")[0]
    return host in ("www.gauging.com.sg", "gauging.com.sg")


def normalize_url(raw: str, base_url: str) -> str:
    cleaned = unescape(raw.strip()).replace("&amp;", "&")
    if not cleaned or cleaned.startswith(("mailto:", "tel:", "javascript:", "data:")):
        return ""
    joined = urljoin(base_url, cleaned)
    parsed = urlparse(joined)
    if parsed.scheme not in ("http", "https"):
        return ""
    netloc = parsed.netloc
    if is_same_ga_domain(netloc):
        netloc = "www.gauging.com.sg"
    safe_path = quote(unquote(parsed.path), safe="/:@!$&'()*+,;=-._~")
    return parsed._replace(netloc=netloc, path=safe_path, fragment="").geturl()


def is_pdf_url(url: str) -> bool:
    lower = url.lower()
    if any(bad in lower for bad in IGNORE_PDF_SUBSTRINGS):
        return False
    path = urlparse(url).path.lower()
    return path.endswith(".pdf") or ".pdf" in path


def is_crawlable_page(url: str) -> bool:
    parsed = urlparse(url)
    if not is_same_ga_domain(parsed.netloc):
        return False
    path = parsed.path.lower()
    if path.endswith(STATIC_EXTS) or is_pdf_url(url):
        return False
    # Ignore Apache directory-listing sort query permutations (?C=N;O=D)
    if parsed.query and re.search(r"(^|&)C=[NMSD];O=[AD]", parsed.query):
        return False
    # Prevent infinite relative-path traps (e.g. /page/page/page/...)
    segments = [s for s in path.split("/") if s]
    if len(segments) > 4 or len(segments) != len(set(segments)):
        return False
    return True


def safe_filename(url: str) -> str:
    path = unquote(urlparse(url).path)
    name = Path(path).name or "document.pdf"
    name = re.sub(r'[<>:"/\\|?*]', "_", name).strip()
    if not name.lower().endswith(".pdf"):
        name += ".pdf"
    if len(name) < 8:
        digest = hashlib.md5(url.encode("utf-8")).hexdigest()[:8]
        name = f"doc_{digest}.pdf"
    return name


def extract_pdf_text(pdf_path: Path) -> Path | None:
    try:
        from pypdf import PdfReader

        reader = PdfReader(str(pdf_path))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        if len(text.strip()) < 50:
            return None
        txt_path = pdf_path.with_suffix(".txt")
        header = f"# {pdf_path.stem}\n\nSource: {pdf_path.name}\n\n"
        txt_path.write_text(header + text, encoding="utf-8")
        return txt_path
    except Exception as exc:  # noqa: BLE001
        logger.debug("Text extraction failed for %s: %s", pdf_path.name, exc)
        return None


def save_discovered_checkpoint(pdf_sources: dict[str, set[str]]) -> None:
    DISCOVERED_PATH.parent.mkdir(parents=True, exist_ok=True)
    serializable = {k: sorted(v) for k, v in sorted(pdf_sources.items())}
    DISCOVERED_PATH.write_text(json.dumps(serializable, indent=2), encoding="utf-8")


async def crawl_all_pages(
    client: httpx.AsyncClient,
    *,
    max_concurrency: int = 2,
    delay: float = 0.35,
    max_depth: int = 3,
    max_pages: int = 2500,
) -> tuple[set[str], dict[str, set[str]], int, bool]:
    """Polite BFS crawl from /home with depth/trap caps and circuit breaker."""
    visited: set[str] = set()
    queued: set[str] = set()
    queue: asyncio.Queue[tuple[str, int]] = asyncio.Queue()
    pdf_sources: dict[str, set[str]] = {}
    failed_pages = 0
    consecutive_timeouts = 0
    aborted_rate_limit = False

    for u in START_URLS:
        nu = normalize_url(u, u)
        if nu and nu not in queued:
            queued.add(nu)
            queue.put_nowait((nu, 0))

    sem = asyncio.Semaphore(max_concurrency)

    async def worker() -> None:
        nonlocal failed_pages, consecutive_timeouts, aborted_rate_limit
        while True:
            try:
                url, depth = await asyncio.wait_for(queue.get(), timeout=2.0)
            except asyncio.TimeoutError:
                return
            try:
                if aborted_rate_limit or len(visited) >= max_pages or url in visited:
                    continue
                visited.add(url)
                if len(visited) % 100 == 0:
                    save_discovered_checkpoint(pdf_sources)
                    logger.info(
                        "Crawled %d/%d pages | queued=%d | unique PDFs=%d",
                        len(visited),
                        max_pages,
                        queue.qsize(),
                        len(pdf_sources),
                    )

                async with sem:
                    await asyncio.sleep(delay)
                    try:
                        resp = await client.get(url, timeout=20.0)
                        consecutive_timeouts = 0
                    except (httpx.ConnectTimeout, httpx.ReadTimeout, httpx.ConnectError):
                        failed_pages += 1
                        consecutive_timeouts += 1
                        if consecutive_timeouts >= 12:
                            aborted_rate_limit = True
                            logger.warning(
                                "Circuit breaker tripped (%d consecutive timeouts); pausing crawl cleanly.",
                                consecutive_timeouts,
                            )
                        continue
                    except Exception:
                        failed_pages += 1
                        continue

                if resp.status_code >= 400:
                    failed_pages += 1
                    continue

                ctype = resp.headers.get("content-type", "").lower()
                if "pdf" in ctype:
                    pdf_sources.setdefault(url, set()).add(url)
                    continue
                if "html" not in ctype and "text" not in ctype:
                    continue

                html = resp.text
                for raw_href in HREF_RE.findall(html):
                    full = normalize_url(raw_href, str(resp.url))
                    if not full:
                        continue
                    if is_pdf_url(full):
                        pdf_sources.setdefault(full, set()).add(url)
                    elif depth < max_depth and is_crawlable_page(full) and full not in queued:
                        queued.add(full)
                        queue.put_nowait((full, depth + 1))

                for raw_pdf in RAW_PDF_RE.findall(html):
                    full = normalize_url(raw_pdf, str(resp.url))
                    if full and is_pdf_url(full):
                        pdf_sources.setdefault(full, set()).add(url)
            finally:
                queue.task_done()

    workers = [asyncio.create_task(worker()) for _ in range(max_concurrency)]
    await queue.join()
    for w in workers:
        w.cancel()
    await asyncio.gather(*workers, return_exceptions=True)

    save_discovered_checkpoint(pdf_sources)
    return visited, pdf_sources, failed_pages, aborted_rate_limit


async def download_all_pdfs(
    client: httpx.AsyncClient,
    pdf_sources: dict[str, set[str]],
    *,
    max_concurrency: int = 2,
    delay: float = 0.25,
) -> dict:
    """Download every discovered PDF politely (skipping valid existing files) and extract .txt."""
    DATASHEETS_DIR.mkdir(parents=True, exist_ok=True)
    sem = asyncio.Semaphore(max_concurrency)

    downloaded: list[dict] = []
    skipped: list[dict] = []
    failed: list[dict] = []
    newly_extracted_txt = 0

    urls = sorted(pdf_sources.keys())
    total = len(urls)
    done_count = 0

    async def fetch_one(url: str) -> None:
        nonlocal done_count, newly_extracted_txt
        fname = safe_filename(url)
        pdf_path = DATASHEETS_DIR / fname
        txt_path = pdf_path.with_suffix(".txt")

        if pdf_path.exists() and pdf_path.stat().st_size > 1000:
            if not txt_path.exists():
                if extract_pdf_text(pdf_path):
                    newly_extracted_txt += 1
            skipped.append({"url": url, "file": fname})
            done_count += 1
            return

        async with sem:
            await asyncio.sleep(delay)
            try:
                resp = await client.get(url, timeout=40.0)
                if resp.status_code >= 400:
                    failed.append({"url": url, "status": resp.status_code, "error": f"HTTP {resp.status_code}"})
                    return
                content = resp.content
                ctype = resp.headers.get("content-type", "").lower()
                is_magic_pdf = content[:5] == b"%PDF-"
                if not is_magic_pdf and "pdf" not in ctype:
                    failed.append({
                        "url": url,
                        "status": resp.status_code,
                        "error": f"Not a valid PDF (content-type={ctype or 'unknown'}, bytes={len(content)})",
                    })
                    return
                if len(content) < 500:
                    failed.append({"url": url, "status": resp.status_code, "error": f"Too small ({len(content)} bytes)"})
                    return

                pdf_path.write_bytes(content)
                extracted = extract_pdf_text(pdf_path)
                if extracted:
                    newly_extracted_txt += 1
                downloaded.append({
                    "url": url,
                    "file": fname,
                    "bytes": len(content),
                    "txt_extracted": bool(extracted),
                    "host": urlparse(url).netloc,
                })
            except Exception as exc:  # noqa: BLE001
                failed.append({"url": url, "status": None, "error": f"{type(exc).__name__}: {exc}"})
            finally:
                done_count += 1
                if done_count % 50 == 0 or done_count == total:
                    logger.info(
                        "Download progress: %d/%d | downloaded=%d skipped=%d failed=%d",
                        done_count,
                        total,
                        len(downloaded),
                        len(skipped),
                        len(failed),
                    )

    await asyncio.gather(*(fetch_one(u) for u in urls))
    return {
        "discovered_pdfs": total,
        "downloaded": downloaded,
        "skipped_existing": skipped,
        "failed": failed,
        "newly_extracted_txt": newly_extracted_txt,
    }


async def run_cli() -> None:
    parser = argparse.ArgumentParser(description="Polite GA datasheet crawler & downloader")
    parser.add_argument("--concurrency", type=int, default=2, help="Max concurrent requests (default: 2)")
    parser.add_argument("--delay", type=float, default=0.35, help="Per-request delay in seconds (default: 0.35)")
    parser.add_argument("--max-depth", type=int, default=3, help="Max BFS depth (default: 3)")
    parser.add_argument("--max-pages", type=int, default=2500, help="Max HTML pages to crawl (default: 2500)")
    parser.add_argument("--download-only", action="store_true", help="Download from saved data/discovered_pdf_urls.json")
    args = parser.parse_args()

    t0 = time.perf_counter()
    limits = httpx.Limits(max_connections=max(args.concurrency * 2, 4), max_keepalive_connections=args.concurrency)
    async with httpx.AsyncClient(
        follow_redirects=True,
        headers={"User-Agent": USER_AGENT},
        limits=limits,
        http2=False,
    ) as client:
        if args.download_only and DISCOVERED_PATH.exists():
            raw = json.loads(DISCOVERED_PATH.read_text(encoding="utf-8"))
            pdf_sources = {k: set(v) for k, v in raw.items()}
            visited: set[str] = set()
            failed_pages = 0
            aborted = False
            logger.info("Loaded %d saved PDF URLs from %s", len(pdf_sources), DISCOVERED_PATH)
        else:
            logger.info(
                "Starting polite crawl from %s (concurrency=%d, delay=%.2fs, max_depth=%d, max_pages=%d)",
                START_URLS[0],
                args.concurrency,
                args.delay,
                args.max_depth,
                args.max_pages,
            )
            visited, pdf_sources, failed_pages, aborted = await crawl_all_pages(
                client,
                max_concurrency=args.concurrency,
                delay=args.delay,
                max_depth=args.max_depth,
                max_pages=args.max_pages,
            )

        dl_report = await download_all_pdfs(
            client,
            pdf_sources,
            max_concurrency=args.concurrency,
            delay=max(args.delay * 0.7, 0.15),
        )

    host_counts = Counter(urlparse(u).netloc for u in pdf_sources)
    fail_reasons = Counter(f.get("error", "unknown")[:45] for f in dl_report["failed"])

    report = {
        "elapsed_seconds": round(time.perf_counter() - t0, 1),
        "aborted_rate_limit": aborted,
        "pages_crawled": len(visited),
        "pages_failed": failed_pages,
        "pdf_hosts": dict(host_counts),
        "discovered_pdfs": dl_report["discovered_pdfs"],
        "downloaded_count": len(dl_report["downloaded"]),
        "skipped_existing_count": len(dl_report["skipped_existing"]),
        "failed_count": len(dl_report["failed"]),
        "newly_extracted_txt": dl_report["newly_extracted_txt"],
        "failure_summary": dict(fail_reasons),
        "downloaded": dl_report["downloaded"],
        "failed": dl_report["failed"],
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    logger.info("Saved full harvest report to %s", REPORT_PATH)
    print(json.dumps({k: v for k, v in report.items() if k not in ("downloaded", "failed")}, indent=2))


if __name__ == "__main__":
    asyncio.run(run_cli())
