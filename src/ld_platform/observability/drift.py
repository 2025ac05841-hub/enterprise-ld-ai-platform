from __future__ import annotations

from typing import Any

import numpy as np

from ld_platform.db import Database
from ld_platform.settings import Settings
from ld_platform.utils import json_loads, new_id, read_json, utcnow_iso, write_json


def _psi(baseline: list[float], current: list[float], bins: int = 5) -> float:
    if not baseline or not current:
        return 0.0
    combined = sorted(set(baseline + current))
    if len(combined) < 2:
        return 0.0
    edges = np.quantile(combined, np.linspace(0, 1, bins + 1))
    edges = np.unique(edges)
    if len(edges) < 2:
        return 0.0
    base_counts, _ = np.histogram(baseline, bins=edges)
    curr_counts, _ = np.histogram(current, bins=edges)
    base_pct = np.maximum(base_counts / max(len(baseline), 1), 0.0001)
    curr_pct = np.maximum(curr_counts / max(len(current), 1), 0.0001)
    return float(np.sum((curr_pct - base_pct) * np.log(curr_pct / base_pct)))


class DriftService:
    def __init__(self, db: Database, settings: Settings):
        self.db = db
        self.settings = settings
        self.config = settings.load_yaml("drift_thresholds.yaml")
        self.baseline_path = settings.data_dir / "drift" / "baseline.json"

    def reset_baseline(self) -> None:
        if self.baseline_path.exists():
            self.baseline_path.unlink()

    def evaluate(self, window_start: str | None = None, window_end: str | None = None) -> list[dict[str, Any]]:
        rows = self.db.query(
            "SELECT employee_id, feature_name, value_json FROM feature_online ORDER BY employee_id, feature_name"
        )
        if not rows:
            return []
        by_feature: dict[str, list[float]] = {}
        for row in rows:
            value = json_loads(row["value_json"])
            if isinstance(value, (int, float)):
                by_feature.setdefault(row["feature_name"], []).append(float(value))
        baseline = read_json(self.baseline_path, None)
        initialized = baseline is None
        if baseline is None:
            baseline = {}
        thresholds = self.config.get("psi", {})
        monitor_threshold = float(thresholds.get("monitor", 0.25))
        stable_threshold = float(thresholds.get("stable", 0.10))
        metrics: list[dict[str, Any]] = []
        updated_baseline = dict(baseline)
        for feature_name, current in sorted(by_feature.items()):
            if feature_name not in updated_baseline:
                updated_baseline[feature_name] = current
            reference = [float(value) for value in updated_baseline.get(feature_name, current)]
            psi = round(_psi(reference, current), 4)
            if psi <= stable_threshold:
                status = "STABLE"
            elif psi <= monitor_threshold:
                status = "MONITOR"
            else:
                status = "DRIFT"
            metric = {
                "metric_id": new_id("DRIFT"),
                "feature_name": feature_name,
                "window_start": window_start or self.settings.demo_as_of.isoformat(),
                "window_end": window_end or self.settings.demo_as_of.isoformat(),
                "statistic": "PSI",
                "value": psi,
                "threshold": monitor_threshold,
                "status": status,
                "detected_at": utcnow_iso(),
            }
            self.db.insert("drift_metrics", metric)
            metrics.append({**metric, "baseline_initialized": initialized})
        write_json(self.baseline_path, updated_baseline)
        return metrics

    def latest(self) -> list[dict[str, Any]]:
        rows = self.db.query(
            "SELECT * FROM drift_metrics ORDER BY detected_at DESC LIMIT 100"
        )
        latest: dict[str, dict[str, Any]] = {}
        for row in rows:
            latest.setdefault(row["feature_name"], row)
        return sorted(latest.values(), key=lambda row: row["feature_name"])
