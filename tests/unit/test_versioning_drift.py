from __future__ import annotations

from ld_platform.utils import write_json


def test_manifest_and_plan_snapshots(seeded):
    manifest = seeded.versions.manifest()
    assert manifest["dataset"] is not None
    assert manifest["dataset"]["version"] == "v1"
    assert len(manifest["feature_definitions"]) == 24
    assert len(manifest["rule_versions"]) == 5
    assert len(manifest["plans"]) == 3
    assert len(manifest["timelines"]) == 2
    for plan in manifest["plans"]:
        integrity = seeded.versions.snapshot_integrity(plan["plan_id"], 1)
        assert integrity["status"] == "PASS"
        assert integrity["modules"] > 0
        assert integrity["total_hours"] > 0


def test_drift_baseline_is_stable(seeded):
    metrics = seeded.drift.latest()
    assert metrics
    assert all(metric["status"] == "STABLE" for metric in metrics)
    assert all(metric["value"] == 0.0 for metric in metrics)


def test_drift_detects_distribution_change(fresh):
    fresh.drift.evaluate()
    baseline = {"weighted_skill_gap": [0.0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.09]}
    write_json(fresh.drift.baseline_path, baseline)
    metrics = fresh.drift.evaluate()
    weighted = next(metric for metric in metrics if metric["feature_name"] == "weighted_skill_gap")
    assert weighted["status"] in {"MONITOR", "DRIFT"}
    assert weighted["value"] > 0.10
