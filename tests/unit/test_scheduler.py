from __future__ import annotations

import json
from datetime import date

import pytest

from ld_platform.models import ScheduleChangedEvent


def test_mandatory_onboarding_schedule_example(seeded):
    plan = seeded.plans.get_plan("PLAN-EMP-1001-ONBOARDING-v1")
    timeline = plan["timeline_versions"][0]
    diff = timeline["diff"]
    assert diff["old_end_date"] == "2027-01-29"
    assert diff["new_end_date"] == "2027-08-06"
    assert diff["weekly_learning_hours"] == pytest.approx(1.5)
    assert diff["end_shift_days"] > 180
    assert diff["invariants"]["completed_preserved"] is True
    assert diff["invariants"]["prerequisites_intact"] is True
    assert diff["invariants"]["capacity_positive"] is True
    assert diff["feasibility"]["status"] == "FEASIBLE"
    assert len(diff["completed_preserved"]) == 2


def test_case3_infeasible_escalation(seeded):
    plan = seeded.plans.get_plan("PLAN-EMP-3077-POC-v1")
    timeline = plan["timeline_versions"][0]
    diff = timeline["diff"]
    assert diff["feasibility"]["status"] == "INFEASIBLE"
    assert diff["feasibility"]["hard_deadline"] == "2026-12-28"
    assert diff["feasibility"]["required_weekly_hours"] == pytest.approx(6.67, abs=0.01)
    assert diff["feasibility"]["options"]
    assert any("deadline" in option.lower() for option in diff["feasibility"]["options"])


def test_event_idempotency(fresh):
    plan = fresh.plans.get_plan("PLAN-EMP-2045-PROMOTION-v1")
    event = ScheduleChangedEvent(
        employee_id="EMP-2045",
        plan_id=plan["plan_id"],
        effective_from=date(2027, 1, 4),
        weekly_learning_hours=2.0,
        reason="reduced_learning_capacity",
    )
    first = fresh.schedules.emit(event)
    second = fresh.schedules.emit(event)
    assert first["idempotent_replay"] is False
    assert second["idempotent_replay"] is True
    count = fresh.db.count("timeline_versions", "plan_id=?", (plan["plan_id"],))
    assert count == 1


def test_timeline_approval_versions_plan(fresh):
    timeline = fresh.db.query_one(
        "SELECT timeline_id FROM timeline_versions WHERE plan_id='PLAN-EMP-1001-ONBOARDING-v1'"
    )
    updated = fresh.schedules.approve_timeline(timeline["timeline_id"], "EMP-7001", "lnd_partner", "ok")
    assert updated["status"] == "approved"
    assert updated["plan_version"] == 2
    assert updated["end_date"] == "2027-08-06"
    assert updated["completed_hours"] == pytest.approx(20.0)
    integrity = fresh.versions.snapshot_integrity(updated["plan_id"], 2)
    assert integrity["status"] == "PASS"


def test_failed_event_retry_is_reported(fresh):
    fresh.db.insert(
        "event_outbox",
        {
            "event_id": "EVT-BAD-1",
            "event_type": "ScheduleChanged",
            "event_version": "1.0",
            "aggregate_id": "PLAN-MISSING",
            "payload_json": json.dumps(
                {
                    "employee_id": "EMP-9999",
                    "plan_id": "PLAN-MISSING",
                    "effective_from": "2027-01-04",
                    "weekly_learning_hours": 2.0,
                    "reason": "other",
                }
            ),
            "occurred_at": "2027-01-01T00:00:00+00:00",
            "idempotency_key": "bad-event-1",
            "status": "FAILED",
            "retry_count": 1,
        },
    )
    results = fresh.schedules.retry_failed_events()
    assert results[0]["status"] == "FAILED"
    row = fresh.db.query_one("SELECT status, retry_count FROM event_outbox WHERE event_id='EVT-BAD-1'")
    assert row["status"] == "FAILED"
    assert row["retry_count"] == 2


def test_plan_rollback_restores_prior_snapshot(fresh):
    plan_id = "PLAN-EMP-1001-ONBOARDING-v1"
    timeline = fresh.db.query_one(
        "SELECT timeline_id FROM timeline_versions WHERE plan_id=?", (plan_id,)
    )
    fresh.schedules.approve_timeline(timeline["timeline_id"], "EMP-7001", "lnd_partner", "ok")
    rolled = fresh.plans.rollback_plan(
        plan_id,
        1,
        actor_id="EMP-7001",
        actor_role="lnd_partner",
        comments="test rollback",
    )
    assert rolled["plan_version"] == 3
    assert rolled["status"] == "approved"
    assert rolled["end_date"] == "2027-01-29"
    assert rolled["completed_hours"] == 0
    integrity = fresh.versions.snapshot_integrity(plan_id, 3)
    assert integrity["status"] == "PASS"


def test_timeline_rejection_keeps_plan(fresh):
    timeline = fresh.db.query_one(
        "SELECT timeline_id FROM timeline_versions WHERE plan_id='PLAN-EMP-3077-POC-v1'"
    )
    rejected = fresh.schedules.reject_timeline(timeline["timeline_id"], "EMP-7001", "lnd_partner", "no")
    assert rejected["approval_status"] == "REJECTED"
    plan = fresh.plans.get_plan("PLAN-EMP-3077-POC-v1")
    assert plan["status"] == "approved"
    assert plan["end_date"] == "2026-12-25"
