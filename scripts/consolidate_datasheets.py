"""Consolidate all datasheet documents into data/datasheets/.

Moves/copies supported documents from older harvest/staging folders into the
canonical datasheet directory:

  data/datasheets/

It preserves unique files, skips exact duplicates, and suffixes name collisions
with a short content hash.
"""

from __future__ import annotations

import hashlib
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md"}
TARGET = ROOT / "data" / "datasheets"

# Move from old data harvest folders. Copy from gauging-datasheets because it is
# a source/staging folder outside data/ and may be useful for manual reference.
MOVE_SOURCE_DIRS = [
    ROOT / "data" / "downloaded_pdf",
    ROOT / "data" / "datasheets" / "downloaded_pdf",
]
COPY_SOURCE_DIRS = [
    ROOT / "gauging-datasheets",
]


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def safe_target_for(source: Path) -> tuple[Path, bool]:
    """Return target path and whether an identical file already exists."""
    TARGET.mkdir(parents=True, exist_ok=True)
    target = TARGET / source.name
    source_hash = file_hash(source)

    if target.exists():
        if target.is_file() and file_hash(target) == source_hash:
            return target, True
        target = TARGET / f"{source.stem}_{source_hash[:8]}{source.suffix}"

    return target, False


def iter_supported_files(source_dir: Path):
    if not source_dir.exists():
        return
    for path in source_dir.rglob("*"):
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS:
            # Avoid reprocessing files already in the canonical root itself.
            if path.parent == TARGET:
                continue
            yield path


def consolidate() -> dict[str, int]:
    stats = {
        "moved": 0,
        "copied": 0,
        "duplicates_skipped": 0,
        "renamed_collisions": 0,
        "old_dirs_removed": 0,
    }

    for source_dir in MOVE_SOURCE_DIRS:
        for source in list(iter_supported_files(source_dir) or []):
            target, duplicate = safe_target_for(source)
            if duplicate:
                source.unlink()
                stats["duplicates_skipped"] += 1
                continue
            if target.name != source.name:
                stats["renamed_collisions"] += 1
            shutil.move(str(source), str(target))
            stats["moved"] += 1

        if source_dir.exists():
            try:
                source_dir.rmdir()
                stats["old_dirs_removed"] += 1
            except OSError:
                # Leave non-empty directories alone.
                pass

    for source_dir in COPY_SOURCE_DIRS:
        for source in list(iter_supported_files(source_dir) or []):
            target, duplicate = safe_target_for(source)
            if duplicate:
                stats["duplicates_skipped"] += 1
                continue
            if target.name != source.name:
                stats["renamed_collisions"] += 1
            shutil.copy2(source, target)
            stats["copied"] += 1

    return stats


def main() -> None:
    stats = consolidate()
    total_files = sum(
        1
        for p in TARGET.iterdir()
        if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
    )
    print(f"Consolidated datasheets into: {TARGET}")
    print(stats)
    print(f"Canonical datasheet files: {total_files}")


if __name__ == "__main__":
    main()
