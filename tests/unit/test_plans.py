from __future__ import annotations

from datetime import date

import pytest

from ld_platform.planning.rubrics import score_evaluation


def test_demo_plans(seeded):
    case1 = seeded.plans.get_plan("PLAN-EMP-1001-ONBOARDING-v1")
    assert case1["total_hours"] == pytest.approx(70.0)
    assert case1["completed_hours"] == pytest.approx(20.0)
    assert case1["remaining_hours"] == pytest.approx(50.0)
    assert case1["start_date"] == "2026-11-09"
    assert case1["end_date"] == "2027-01-29"
    assert len(case1["modules"]) == 8
    assert case1["status"] == "change_pending_approval"

    case2 = seeded.plans.get_plan("PLAN-EMP-2045-PROMOTION-v1")
    assert case2["total_hours"] == pytest.approx(62.0)
    assert case2["completed_hours"] == pytest.approx(44.0)
    assert case2["remaining_hours"] == pytest.approx(18.0)
    assert len(case2["modules"]) == 7
    assert case2["status"] == "approved"

    case3 = seeded.plans.get_plan("PLAN-EMP-3077-POC-v1")
    assert case3["total_hours"] == pytest.approx(48.0)
    assert case3["completed_hours"] == pytest.approx(28.0)
    assert case3["remaining_hours"] == pytest.approx(20.0)
    assert len(case3["modules"]) == 6
    assert case3["status"] == "change_pending_approval"


def test_plan_prerequisites_and_rubrics(seeded):
    plan = seeded.plans.get_plan("PLAN-EMP-1001-ONBOARDING-v1")
    sequence = {module["module_id"]: module["sequence_no"] for module in plan["modules"]}
    for row in seeded.db.query("SELECT module_id, prerequisite_module_id FROM module_prerequisites"):
        if row["module_id"] in sequence and row["prerequisite_module_id"] in sequence:
            assert sequence[row["prerequisite_module_id"]] < sequence[row["module_id"]]
    assert all(module["rubric_id"] for module in plan["modules"])
    assert all(module["reviewer_role"] for module in plan["modules"])


def test_plan_generation_approval_and_evaluation(seed_only):
    plan = seed_only.plans.generate("EMP-1001", date(2026, 11, 1))
    assert plan["status"] == "pending_approval"
    assert plan["total_hours"] == pytest.approx(70.0)
    approved = seed_only.plans.approve_plan(plan["plan_id"], "EMP-7001", "lnd_partner", "test")
    assert approved["status"] == "approved"
    module = next(module for module in approved["modules"] if module["module_id"] == "MOD-ONB-JAVA")
    criteria = seed_only.db.query(
        "SELECT criterion_id FROM rubric_criteria WHERE rubric_id=?", (module["rubric_id"],)
    )
    scores = {criterion["criterion_id"]: 5.0 for criterion in criteria}
    evaluation = seed_only.plans.evaluate(
        plan["plan_id"],
        "MOD-ONB-JAVA",
        scores,
        reviewer_id="EMP-5001",
        reviewer_role="sme",
        comments="test",
    )
    assert evaluation["status"] == "completed"
    assert evaluation["passed"] == 1
    assert evaluation["total_score"] == pytest.approx(1.0)


def test_rubric_scoring_thresholds(seed_only):
    rubric_id = "RUB-MOD-ONB-JAVA-v1"
    criteria = seed_only.db.query(
        "SELECT criterion_id FROM rubric_criteria WHERE rubric_id=?", (rubric_id,)
    )
    perfect = score_evaluation(seed_only.db, rubric_id, {row["criterion_id"]: 5.0 for row in criteria})
    failing = score_evaluation(seed_only.db, rubric_id, {row["criterion_id"]: 1.0 for row in criteria})
    assert perfect["passed"] is True
    assert perfect["total_score"] == pytest.approx(1.0)
    assert failing["passed"] is False
    with pytest.raises(ValueError):
        score_evaluation(seed_only.db, rubric_id, {})


def test_progress_is_capped_at_planned_hours(seed_only):
    plan = seed_only.plans.generate("EMP-1001", date(2026, 11, 1))
    seed_only.plans.approve_plan(plan["plan_id"], "EMP-7001", "lnd_partner")
    updated = seed_only.plans.mark_progress(plan["plan_id"], "MOD-ONB-JAVA", 999)
    module = next(module for module in updated["modules"] if module["module_id"] == "MOD-ONB-JAVA")
    assert module["completed_hours"] == pytest.approx(10.0)
    assert module["status"] == "completed"
