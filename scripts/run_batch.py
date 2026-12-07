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
    summary = container.pipeline.run(
        force_seed=False,
        as_of=container.settings.demo_as_of,
        include_events=False,
    )
    print(json.dumps(summary, indent=2, default=str))


if __name__ == "__main__":
    main()
