from __future__ import annotations

import pytest

from ld_platform.utils import utcnow_iso


def test_case_features(seeded):
    case1 = seeded.feature_engine.compute("EMP-1001")
    assert case1["weighted_skill_gap"] == pytest.approx(0.5758, abs=0.001)
    assert case1["weekly_available_learning_hours"] == pytest.approx(5.0, abs=0.001)
    assert case1["study_capacity_index"] == pytest.approx(0.8333, abs=0.001)
    assert case1["prerequisite_depth"] == 4

    case2 = seeded.feature_engine.compute("EMP-2045")
    assert case2["weighted_skill_gap"] == pytest.approx(0.4417, abs=0.001)
    assert case2["weekly_available_learning_hours"] == pytest.approx(6.0, abs=0.001)

    case3 = seeded.feature_engine.compute("EMP-3077")
    assert case3["stack_overlap_ratio"] == pytest.approx(0.5, abs=0.001)
    assert case3["weekly_available_learning_hours"] == pytest.approx(4.9, abs=0.001)
    assert case3["prerequisite_depth"] == 5

    case4 = seeded.feature_engine.compute("EMP-4099")
    assert case4["weekly_available_learning_hours"] == pytest.approx(4.0, abs=0.001)
    assert case4["capacity_confidence"] == pytest.approx(0.3, abs=0.001)


def test_offline_online_parity(seeded):
    for employee in seeded.db.query("SELECT employee_id FROM employees ORDER BY employee_id"):
        report = seeded.features.parity_report(employee["employee_id"])
        assert report["status"] == "PASS", report
        assert report["compared_features"] > 0


def test_feature_store_has_no_duplicate_online_rows(seeded):
    rows = seeded.db.query(
        """
        SELECT employee_id, feature_name, feature_version, COUNT(*) AS count
        FROM feature_online
        GROUP BY employee_id, feature_name, feature_version
        HAVING COUNT(*) > 1
        """
    )
    assert rows == []


def test_plan_outcomes_do_not_leak_into_features(fresh):
    before = fresh.feature_engine.compute("EMP-1001")
    fresh.db.insert(
        "plans",
        {
            "plan_id": "PLAN-LEAK-TEST",
            "employee_id": "EMP-1001",
            "track": "onboarding",
            "plan_version": 1,
            "status": "approved",
            "target_role_id": "ROLE-SE1",
            "target_jd_id": "JD-SE1",
            "assignment_id": None,
            "created_at": utcnow_iso(),
            "created_by": "test",
            "based_on_json": "{}",
            "approval_id": None,
        },
    )
    fresh.db.insert(
        "evaluations",
        {
            "evaluation_id": "EVAL-LEAK-TEST",
            "plan_id": "PLAN-LEAK-TEST",
            "module_id": "MOD-ONB-JAVA",
            "rubric_id": "RUB-MOD-ONB-JAVA-v1",
            "reviewer_role": "SME",
            "scheduled_at": "2026-10-01T17:00:00+00:00",
            "completed_at": "2026-10-02T17:00:00+00:00",
            "scores_json": "{}",
            "total_score": 1.0,
            "passed": 1,
            "evidence_uri": "synthetic://leak",
            "sign_off_json": "{}",
            "status": "completed",
        },
    )
    after = fresh.feature_engine.compute("EMP-1001")
    assert after["weighted_skill_gap"] == before["weighted_skill_gap"]
    assert after["promotion_readiness_score"] == before["promotion_readiness_score"]


def test_leave_changes_capacity_not_capability(fresh):
    before = fresh.feature_engine.compute("EMP-2045")
    fresh.db.insert(
        "schedule_signals",
        {
            "signal_id": "SIG-TEST-LEAVE",
            "employee_id": "EMP-2045",
            "signal_type": "leave",
            "start_datetime": "2026-11-03T00:00:00+00:00",
            "end_datetime": "2026-11-16T00:00:00+00:00",
            "weekly_hours_override": None,
            "impact_factor": 1.0,
            "source_system": "test",
            "approved": 1,
            "version": "1.0",
            "ingested_at": utcnow_iso(),
        },
    )
    after = fresh.feature_engine.compute("EMP-2045")
    assert after["weekly_available_learning_hours"] < before["weekly_available_learning_hours"]
    assert after["weighted_skill_gap"] == before["weighted_skill_gap"]
    assert after["promotion_readiness_score"] == before["promotion_readiness_score"]


def test_fairness_report_is_available(seeded):
    report = seeded.fairness.report()
    assert report["status"] in {"PASS", "REVIEW"}
    assert report["groups"]
    assert "leave" in report["note"].lower()
