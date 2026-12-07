from __future__ import annotations

from datetime import date
from pathlib import Path

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Runtime settings. Every path can be overridden with an LD_* env var."""

    model_config = SettingsConfigDict(env_prefix="LD_", env_file=".env", extra="ignore")

    project_root: Path = PROJECT_ROOT
    data_dir: Path = PROJECT_ROOT / "data" / "runtime"
    synthetic_dir: Path = PROJECT_ROOT / "data" / "synthetic"
    config_dir: Path = PROJECT_ROOT / "config"
    sqlite_filename: str = "ld_platform.db"
    duckdb_filename: str = "ld_olap.duckdb"
    chroma_dirname: str = "chroma"
    vector_collection: str = "ld_documents"
    demo_as_of: date = Field(default_factory=lambda: date(2026, 11, 1))
    demo_actor_id: str = "EMP-2001"
    demo_actor_role: str = "lnd_partner"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    log_level: str = "INFO"

    @property
    def sqlite_path(self) -> Path:
        return self.data_dir / self.sqlite_filename

    @property
    def duckdb_path(self) -> Path:
        return self.data_dir / self.duckdb_filename

    @property
    def chroma_path(self) -> Path:
        return self.data_dir / self.chroma_dirname

    def ensure_dirs(self) -> None:
        for path in (
            self.data_dir,
            self.data_dir / "bronze",
            self.data_dir / "quarantine",
            self.data_dir / "exports",
            self.data_dir / "logs",
            self.synthetic_dir,
            self.chroma_path,
        ):
            path.mkdir(parents=True, exist_ok=True)

    def load_yaml(self, filename: str) -> dict:
        path = self.config_dir / filename
        if not path.exists():
            return {}
        with path.open("r", encoding="utf-8") as handle:
            return yaml.safe_load(handle) or {}


def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_dirs()
    return settings
