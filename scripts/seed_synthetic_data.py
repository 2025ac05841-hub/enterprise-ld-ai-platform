from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ld_platform.services import ServiceContainer
from ld_platform.settings import get_settings


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed the synthetic L&D dataset and demo plans.")
    parser.add_argument("--force", action="store_true", help="Clear runtime data and reseed from scratch.")
    parser.add_argument("--no-events", action="store_true", help="Do not emit the two demo ScheduleChanged events.")
    args = parser.parse_args()
    container = ServiceContainer(get_settings())
    summary = container.pipeline.run(
        force_seed=args.force,
        as_of=container.settings.demo_as_of,
        include_events=not args.no_events,
    )
    print(json.dumps(summary, indent=2, default=str))


if __name__ == "__main__":
    main()
