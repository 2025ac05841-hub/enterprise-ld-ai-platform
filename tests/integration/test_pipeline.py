from __future__ import annotations


def test_pipeline_stages_and_outputs(seeded):
    run = seeded.db.query_one("SELECT * FROM run_logs ORDER BY started_at LIMIT 1")
    assert run is not None
    stages = {
        row["stage"]
        for row in seeded.db.query("SELECT DISTINCT stage FROM run_logs WHERE status='SUCCESS'")
    }
    assert {
        "seed",
        "quality_summary",
        "feature_refresh",
        "plans_and_progress",
        "document_index",
        "olap_refresh",
        "version_manifest",
        "drift_evaluation",
    }.issubset(stages)

    assert seeded.db.count("employees") == 11
    assert seeded.db.count("plans") == 3
    assert seeded.db.count("feature_definitions") == 24
    assert seeded.db.count("rule_versions") == 5
    assert seeded.db.count("dataset_versions") == 1
    assert seeded.vector is not None
    assert seeded.vector.count() >= 20
    assert seeded.olap.summary()["dim_employee"] == 11
    assert seeded.olap.summary()["fact_plan_module"] == 21


def test_dashboard_fairness_and_parity(seeded):
    dashboard = seeded.metrics.dashboard()
    assert dashboard["counts"]["employees"] == 11
    assert dashboard["counts"]["plans"] == 3
    assert dashboard["quality"]["pass_rate"] == 0.9552
    assert dashboard["feature_parity"]["failures"] == 0
    assert dashboard["timelines"]["PENDING"] == 2
    fairness = seeded.fairness.report()
    assert fairness["status"] in {"PASS", "REVIEW"}
    assert fairness["groups"]
