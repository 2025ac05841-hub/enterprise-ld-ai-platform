from __future__ import annotations

from typing import Any

from ld_platform.audit import AuditService
from ld_platform.db import Database
from ld_platform.features.compute import FeatureEngine
from ld_platform.features.fairness import FairnessService
from ld_platform.features.store import FeatureStore
from ld_platform.governance.rbac import RBACService
from ld_platform.ingestion.documents import DocumentIndexer
from ld_platform.ingestion.seed import SyntheticSeeder
from ld_platform.observability.drift import DriftService
from ld_platform.observability.metrics import MetricsService
from ld_platform.orchestration.pipeline import PipelineService
from ld_platform.planning.engine import PlanService
from ld_platform.planning.scheduler import Scheduler
from ld_platform.quality.service import QualityService
from ld_platform.schedule.engine import ScheduleService
from ld_platform.settings import Settings, get_settings
from ld_platform.storage.bronze import BronzeStore
from ld_platform.storage.olap import OlapStore
from ld_platform.storage.silver import SilverWriter
from ld_platform.storage.vector import VectorStore
from ld_platform.versioning.registry import VersionRegistry


class ServiceContainer:
    """Wires the modular monolith. One container per process or test."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        self.settings.ensure_dirs()
        self.db = Database(self.settings.sqlite_path)
        self.audit = AuditService(self.db)
        self.bronze = BronzeStore(self.settings.data_dir / "bronze")
        self.silver = SilverWriter(self.db)
        self.quality = QualityService(self.db, self.settings, self.bronze, self.silver, self.audit)
        self.seeder = SyntheticSeeder(self.db, self.settings, self.quality)
        self.olap = OlapStore(self.settings.duckdb_path)
        self.feature_engine = FeatureEngine(self.db, self.settings)
        self.features = FeatureStore(self.db, self.settings, self.olap, self.feature_engine)
        self.scheduler = Scheduler()
        self.plans = PlanService(self.db, self.settings, self.feature_engine, self.scheduler, self.audit)
        self.schedules = ScheduleService(self.db, self.settings, self.plans, self.scheduler, self.audit)
        self.rbac = RBACService(self.db, self.settings)
        self.versions = VersionRegistry(self.db, self.settings, self.olap)
        self.drift = DriftService(self.db, self.settings)
        self.metrics = MetricsService(self.db, self.settings, self.features, self.plans, self.drift)
        self.fairness = FairnessService(self.db, self.settings, self.feature_engine, self.plans)
        self._vector: VectorStore | None = None
        self._vector_error: str | None = None
        self._documents: DocumentIndexer | None = None
        self.pipeline = PipelineService(
            self.db,
            self.settings,
            self.audit,
            self.seeder,
            self.quality,
            self.features,
            self.plans,
            self.schedules,
            self.documents,
            self.olap,
            self.versions,
            self.drift,
        )

    @property
    def vector(self) -> VectorStore | None:
        if self._vector is None and self._vector_error is None:
            try:
                self._vector = VectorStore(self.settings.chroma_path, self.settings.vector_collection)
            except Exception as exc:  # pragma: no cover - fallback only when chroma is unavailable
                self._vector_error = str(exc)
        return self._vector

    @property
    def documents(self) -> DocumentIndexer:
        if self._documents is None:
            self._documents = DocumentIndexer(self.db, self.vector)
        return self._documents

    def bootstrap(self, force: bool = False) -> dict[str, Any]:
        return self.pipeline.run(force_seed=force, as_of=self.settings.demo_as_of)

    def ensure_bootstrapped(self) -> None:
        if self.db.count("employees") == 0:
            self.bootstrap(force=False)
