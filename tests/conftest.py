from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from ld_platform.services import ServiceContainer
from ld_platform.settings import Settings

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def make_settings() -> Settings:
    temp_dir = Path(tempfile.mkdtemp(prefix="ld-platform-test-"))
    return Settings(
        project_root=PROJECT_ROOT,
        data_dir=temp_dir / "runtime",
        synthetic_dir=temp_dir / "synthetic",
        config_dir=PROJECT_ROOT / "config",
    )


@pytest.fixture(scope="session")
def seeded() -> ServiceContainer:
    container = ServiceContainer(make_settings())
    container.bootstrap(force=True)
    return container


@pytest.fixture()
def fresh() -> ServiceContainer:
    container = ServiceContainer(make_settings())
    container.bootstrap(force=True)
    return container


@pytest.fixture()
def seed_only() -> ServiceContainer:
    container = ServiceContainer(make_settings())
    container.seeder.seed(force=True)
    container.features.refresh()
    return container


@pytest.fixture()
def api_app():
    from ld_platform.api.app import create_app

    return create_app(make_settings())
