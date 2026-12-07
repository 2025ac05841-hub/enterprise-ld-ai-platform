from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ld_platform.services import ServiceContainer
from ld_platform.settings import get_settings


def main() -> None:
    container = ServiceContainer(get_settings())
    container.ensure_bootstrapped()
    result = container.documents.index_all(reset=True)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
