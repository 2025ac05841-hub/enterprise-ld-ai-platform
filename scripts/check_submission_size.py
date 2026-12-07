from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIMIT_MB = 8.0
EXCLUDED_DIRS = {"__pycache__", ".git", ".pytest_cache", ".ruff_cache", ".mypy_cache"}


def main() -> None:
    total = 0
    largest: list[tuple[int, str]] = []
    for path in ROOT.rglob("*"):
        relative = path.relative_to(ROOT).as_posix()
        if relative == "data/runtime" or relative.startswith("data/runtime/"):
            continue
        if set(path.relative_to(ROOT).parts) & EXCLUDED_DIRS:
            continue
        if path.is_file():
            size = path.stat().st_size
            total += size
            largest.append((size, relative))
    largest.sort(reverse=True)
    total_mb = total / (1024 * 1024)
    print(f"Tracked payload (excluding runtime data): {total_mb:.2f} MB / {LIMIT_MB:.2f} MB")
    for size, relative in largest[:15]:
        print(f"{size / 1024:8.1f} KB  {relative}")
    if total_mb > LIMIT_MB:
        print("WARNING: payload exceeds the 8 MB submission limit; use a Drive link for large artefacts.")
        sys.exit(1)


if __name__ == "__main__":
    main()
