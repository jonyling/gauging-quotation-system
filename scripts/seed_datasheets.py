"""Copy gauging-datasheets into data/datasheets for RAG indexing."""

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "gauging-datasheets"
DST = ROOT / "data" / "datasheets"


def main():
    DST.mkdir(parents=True, exist_ok=True)
    if not SRC.exists():
        print(f"Source not found: {SRC}")
        return
    count = 0
    for path in SRC.rglob("*"):
        if path.is_file() and path.suffix.lower() in {".txt", ".md", ".pdf"}:
            rel = path.relative_to(SRC)
            target = DST / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            count += 1
    print(f"Copied {count} files to {DST}")


if __name__ == "__main__":
    main()
