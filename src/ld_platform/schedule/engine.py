from __future__ import annotations

import math
from datetime import date, timedelta
from typing import Any

from ld_platform.audit import AuditService
from ld_platform.db import Database
from ld_platform.models import ScheduleChangedEvent
from ld_platform.planning.engine import PlanService
from ld_platform.planning.scheduler import Scheduler
from ld_platform.settings import Settings
from ld_platform.utils import json_dumps, json_loads, new_id, parse_date, utcnow_iso, week_start


class ScheduleService:
    def __init__(
        self,
        db: Database,
        settings: Settings,
        plan_service: PlanService,
        scheduler: Scheduler,
        audit: AuditService,
    ):
        self.db = db
        self.settings = settings
        self.plan_service = plan_service
        self.scheduler = scheduler
        self.audit = audit

    def emit(self, event: ScheduleChangedEvent, *, actor_id: str = "EMP-2001", actor_role: str = "manager") -> dict[str, Any]:
        idempotency_key = (
            f"schedule:{event.plan_id}:{event.effective_from.isoformat()}:"
            f"{event.weekly_learning_hours}:{event.reason}"
        )
        existing = self.db.query_one("SELECT * FROM event_outbox WHERE idempotency_key=?", (idempotency_key,))
        if existing:
            return {
                "event_id": existing["event_id"],
                "status": existing["status"],
                "idempotent_replay": True,
            }
        event_id = new_id("EVT")
        self.db.insert(
            "event_outbox",
            {
                "event_id": event_id,
                "event_type": "ScheduleChanged",
                "event_version": "1.0",
                "aggregate_id": event.plan_id,
                "payload_json": json_dumps(event.model_dump(mode="json")),
                "occurred_at": utcnow_iso(),
                "idempotency_key": idempotency_key,
                "status": "PENDING",
                "retry_count": 0,
                "processed_at": None,
            },
        )
        self.audit.record(
            actor_id=actor_id,
            actor_role=actor_role,
            action="SCHEDULE_EVENT_EMITTED",
            entity_type="plan",
            entity_id=event.plan_id,
            purpose="schedule_change",
            details={"event_id": event_id, "reason": event.reason, "weekly_hours": event.weekly_learning_hours},
        )
        processed = self.process_event(event_id)
        return {"event_id": event_id, "status": "PROCESSED", "timeline": processed, "idempotent_replay": False}

    def process_event(self, event_id: str) -> dict[str, Any]:
        event = self.db.query_one("SELECT * FROM event_outbox WHERE event_id=?", (event_id,))
        if not event:
            raise ValueError(f"Unknown event: {event_id}")
        if event["status"] == "PROCESSED":
            timeline = self.db.query_one(
                "SELECT * FROM timeline_versions WHERE source_event_id=? ORDER BY created_at DESC LIMIT 1",
                (event_id,),
            )
            return self._timeline_payload(timeline) if timeline else {}
        payload = json_loads(event["payload_json"], {})
        try:
            timeline = self.handle_schedule_change(ScheduleChangedEvent(**payload), event_id=event_id)
        except Exception as exc:
            self.db.execute(
                "UPDATE event_outbox SET status='FAILED', retry_count=retry_count+1 WHERE event_id=?",
                (event_id,),
            )
            self.audit.record(
                actor_id="system",
                actor_role="system",
                action="SCHEDULE_EVENT_FAILED",
                entity_type="plan",
                entity_id=event["aggregate_id"],
                purpose="schedule_change",
                outcome="failed",
                details={"event_id": event_id, "error": str(exc)},
            )
            raise
        self.db.execute(
            "UPDATE event_outbox SET status='PROCESSED', processed_at=? WHERE event_id=?",
            (utcnow_iso(), event_id),
        )
        return timeline

    def process_pending_events(self) -> list[dict[str, Any]]:
        rows = self.db.query("SELECT event_id FROM event_outbox WHERE status='PENDING' ORDER BY occurred_at")
        return [self.process_event(row["event_id"]) for row in rows]

    def retry_failed_events(self) -> list[dict[str, Any]]:
        rows = self.db.query("SELECT event_id FROM event_outbox WHERE status='FAILED' ORDER BY occurred_at")
        results: list[dict[str, Any]] = []
        for row in rows:
            self.db.execute("UPDATE event_outbox SET status='PENDING' WHERE event_id=?", (row["event_id"],))
            try:
                results.append(self.process_event(row["event_id"]))
            except Exception as exc:
                results.append({"event_id": row["event_id"], "status": "FAILED", "error": str(exc)})
        return results

    def handle_schedule_change(self, event: ScheduleChangedEvent, *, event_id: str | None = None) -> dict[str, Any]:
        plan = self.db.query_one("SELECT * FROM plans WHERE plan_id=?", (event.plan_id,))
        if not plan:
            raise ValueError(f"Unknown plan: {event.plan_id}")
        if plan["status"] not in {"approved", "change_pending_approval"}:
            raise ValueError("Schedule changes can only be applied to an approved plan")
        modules = self.db.query(
            "SELECT * FROM plan_modules WHERE plan_id=? ORDER BY sequence_no",
            (event.plan_id,),
        )
        if not modules:
            raise ValueError("Plan has no modules")
        old_end = max(parse_date(module["planned_end"]) for module in modules if module["planned_end"])
        completed = [
            module for module in modules if float(module.get("completed_hours") or 0) >= float(module["planned_hours"])
        ]
        remaining = [
            module for module in modules if float(module.get("completed_hours") or 0) < float(module["planned_hours"])
        ]
        remaining_hours = sum(
            float(module["planned_hours"]) - float(module.get("completed_hours") or 0) for module in remaining
        )
        if event.weekly_learning_hours <= 0:
            raise ValueError("weekly_learning_hours must be positive")
        blackouts = self._blackout_weeks(event.employee_id, event.effective_from)
        scheduled, schedule_summary = self.scheduler.schedule(
            [
                {
                    "module_id": module["module_id"],
                    "duration_hours": module["planned_hours"],
                    "remaining_hours": float(module["planned_hours"]) - float(module.get("completed_hours") or 0),
                }
                for module in remaining
            ],
            event.effective_from,
            event.weekly_learning_hours,
            blackout_weeks=blackouts,
        )
        scheduled, schedule_summary = self.scheduler.normalize(
            scheduled, event.effective_from, event.weekly_learning_hours
        )
        scheduled_by_module = {row["module_id"]: row for row in scheduled}
        new_modules: list[dict[str, Any]] = []
        module_changes: list[dict[str, Any]] = []
        for module in modules:
            if module in completed:
                new_modules.append(
                    {
                        **module,
                        "planned_start": module["planned_start"],
                        "planned_end": module["planned_end"],
                        "status": "completed",
                    }
                )
                continue
            scheduled_row = scheduled_by_module[module["module_id"]]
            new_module = {
                **module,
                "planned_start": scheduled_row["planned_start"],
                "planned_end": scheduled_row["planned_end"],
                "status": module["status"] if module["status"] == "in_progress" else "planned",
            }
            new_modules.append(new_module)
            if (
                new_module["planned_start"] != module["planned_start"]
                or new_module["planned_end"] != module["planned_end"]
            ):
                module_changes.append(
                    {
                        "module_id": module["module_id"],
                        "old_start": module["planned_start"],
                        "old_end": module["planned_end"],
                        "new_start": new_module["planned_start"],
                        "new_end": new_module["planned_end"],
                        "shift_days": (parse_date(new_module["planned_start"]) - parse_date(module["planned_start"])).days,
                    }
                )
        new_end = max(parse_date(module["planned_end"]) for module in new_modules if module["planned_end"])
        hard_deadline = event.hard_deadline or parse_date(plan.get("based_on_json") and json_loads(plan["based_on_json"], {}).get("hard_deadline"))
        feasible = True if not hard_deadline else new_end <= hard_deadline
        warnings: list[str] = []
        if blackouts:
            warnings.append(f"Blackout weeks applied: {', '.join(sorted(day.isoformat() for day in blackouts))}")
        if not feasible:
            warnings.append(f"New plan end {new_end} exceeds the hard deadline {hard_deadline}")
        required_weekly = None
        if hard_deadline and not feasible:
            weeks_available = max(1, math.ceil((hard_deadline - event.effective_from).days / 7))
            required_weekly = round(remaining_hours / weeks_available, 2)
        options = self._options(
            remaining_hours=remaining_hours,
            hard_deadline=hard_deadline,
            new_end=new_end,
            required_weekly=required_weekly,
            remaining=remaining,
        )
        feasibility_status = "FEASIBLE" if feasible else "INFEASIBLE"
        diff = {
            "plan_id": event.plan_id,
            "reason": event.reason,
            "effective_from": event.effective_from.isoformat(),
            "weekly_learning_hours": event.weekly_learning_hours,
            "old_end_date": old_end.isoformat(),
            "new_end_date": new_end.isoformat(),
            "end_shift_days": (new_end - old_end).days,
            "module_changes": module_changes,
            "completed_preserved": [
                {
                    "module_id": module["module_id"],
                    "planned_start": module["planned_start"],
                    "planned_end": module["planned_end"],
                    "completed_hours": float(module.get("completed_hours") or 0),
                }
                for module in completed
            ],
            "checkpoint_changes": [
                {
                    "module_id": change["module_id"],
                    "old_checkpoint": change["old_end"],
                    "new_checkpoint": change["new_end"],
                }
                for change in module_changes
            ],
            "invariants": {
                "completed_preserved": True,
                "prerequisites_intact": self._prerequisites_intact(new_modules),
                "capacity_positive": event.weekly_learning_hours > 0,
                "hard_deadline_met": feasible,
            },
            "feasibility": {
                "status": feasibility_status,
                "hard_deadline": hard_deadline.isoformat() if hard_deadline else None,
                "new_end_date": new_end.isoformat(),
                "remaining_hours": round(remaining_hours, 2),
                "required_weekly_hours": required_weekly,
                "options": options,
            },
            "warnings": warnings,
        }
        snapshot = {
            "plan_id": event.plan_id,
            "plan_version": int(plan["plan_version"]),
            "modules": [
                {
                    "plan_id": module["plan_id"],
                    "module_id": module["module_id"],
                    "sequence_no": module["sequence_no"],
                    "planned_start": module["planned_start"],
                    "planned_end": module["planned_end"],
                    "planned_hours": module["planned_hours"],
                    "completed_hours": module.get("completed_hours") or 0,
                    "status": module["status"],
                }
                for module in new_modules
            ],
            "end_date": new_end.isoformat(),
            "feasible": feasible,
            "hard_deadline": hard_deadline.isoformat() if hard_deadline else None,
        }
        version = int(self.db.count("timeline_versions", "plan_id=?", (event.plan_id,))) + 1
        timeline_id = new_id("TL")
        self.db.insert(
            "timeline_versions",
            {
                "timeline_id": timeline_id,
                "plan_id": event.plan_id,
                "version": version,
                "reason_code": event.reason,
                "source_event_id": event_id,
                "effective_from": event.effective_from.isoformat(),
                "diff_json": json_dumps(diff),
                "snapshot_json": json_dumps(snapshot),
                "approval_status": "PENDING",
                "created_at": utcnow_iso(),
            },
        )
        self.db.execute("UPDATE plans SET status='change_pending_approval' WHERE plan_id=?", (event.plan_id,))
        self.audit.record(
            actor_id="system",
            actor_role="system",
            action="TIMELINE_PROPOSED",
            entity_type="plan",
            entity_id=event.plan_id,
            purpose="schedule_change",
            details={"timeline_id": timeline_id, "feasible": feasible, "warnings": warnings},
            after=diff,
        )
        return self.get_timeline(timeline_id) or {}

    def approve_timeline(
        self,
        timeline_id: str,
        approver_id: str,
        role: str = "manager",
        comments: str = "",
    ) -> dict[str, Any]:
        timeline = self.db.query_one("SELECT * FROM timeline_versions WHERE timeline_id=?", (timeline_id,))
        if not timeline:
            raise ValueError(f"Unknown timeline: {timeline_id}")
        if timeline["approval_status"] == "APPROVED":
            return self.plan_service.get_plan(timeline["plan_id"]) or {}
        snapshot = json_loads(timeline["snapshot_json"], {})
        for module in snapshot.get("modules", []):
            self.db.execute(
                """
                UPDATE plan_modules SET planned_start=?, planned_end=?, status=?
                WHERE plan_id=? AND module_id=?
                """,
                (
                    module["planned_start"],
                    module["planned_end"],
                    module["status"],
                    module["plan_id"],
                    module["module_id"],
                ),
            )
            self.db.execute(
                "UPDATE evaluations SET scheduled_at=? WHERE plan_id=? AND module_id=?",
                (
                    f"{module['planned_end']}T17:00:00+00:00",
                    module["plan_id"],
                    module["module_id"],
                ),
            )
        plan = self.db.query_one("SELECT * FROM plans WHERE plan_id=?", (timeline["plan_id"],))
        new_version = int(plan["plan_version"]) + 1
        self.db.execute(
            "UPDATE plans SET plan_version=?, status='approved' WHERE plan_id=?",
            (new_version, timeline["plan_id"]),
        )
        approval_id = new_id("APR")
        self.db.insert(
            "approvals",
            {
                "approval_id": approval_id,
                "entity_type": "timeline",
                "entity_id": timeline_id,
                "approver_id": approver_id,
                "role": role,
                "decision": "approved",
                "comments": comments,
                "decided_at": utcnow_iso(),
                "version": new_version,
            },
        )
        self.db.execute(
            "UPDATE timeline_versions SET approval_status='APPROVED' WHERE timeline_id=?",
            (timeline_id,),
        )
        plan_snapshot = self.plan_service.get_plan(timeline["plan_id"]) or {}
        self.db.insert(
            "plan_versions",
            {
                "plan_id": timeline["plan_id"],
                "version": new_version,
                "snapshot_json": json_dumps(plan_snapshot),
                "created_at": utcnow_iso(),
                "reason": timeline["reason_code"],
            },
        )
        self.audit.record(
            actor_id=approver_id,
            actor_role=role,
            action="TIMELINE_APPROVED",
            entity_type="plan",
            entity_id=timeline["plan_id"],
            purpose="schedule_change",
            details={"timeline_id": timeline_id, "approval_id": approval_id, "comments": comments},
            before=timeline,
            after=plan_snapshot,
        )
        return plan_snapshot

    def reject_timeline(
        self,
        timeline_id: str,
        approver_id: str,
        role: str = "manager",
        comments: str = "",
    ) -> dict[str, Any]:
        timeline = self.db.query_one("SELECT * FROM timeline_versions WHERE timeline_id=?", (timeline_id,))
        if not timeline:
            raise ValueError(f"Unknown timeline: {timeline_id}")
        approval_id = new_id("APR")
        self.db.insert(
            "approvals",
            {
                "approval_id": approval_id,
                "entity_type": "timeline",
                "entity_id": timeline_id,
                "approver_id": approver_id,
                "role": role,
                "decision": "rejected",
                "comments": comments,
                "decided_at": utcnow_iso(),
                "version": int(timeline["version"]),
            },
        )
        self.db.execute(
            "UPDATE timeline_versions SET approval_status='REJECTED' WHERE timeline_id=?",
            (timeline_id,),
        )
        self.db.execute("UPDATE plans SET status='approved' WHERE plan_id=?", (timeline["plan_id"],))
        self.audit.record(
            actor_id=approver_id,
            actor_role=role,
            action="TIMELINE_REJECTED",
            entity_type="plan",
            entity_id=timeline["plan_id"],
            purpose="schedule_change",
            details={"timeline_id": timeline_id, "comments": comments},
        )
        return self.get_timeline(timeline_id) or {}

    def get_timeline(self, timeline_id: str) -> dict[str, Any] | None:
        timeline = self.db.query_one("SELECT * FROM timeline_versions WHERE timeline_id=?", (timeline_id,))
        return self._timeline_payload(timeline) if timeline else None

    def list_timelines(self, plan_id: str) -> list[dict[str, Any]]:
        rows = self.db.query(
            "SELECT * FROM timeline_versions WHERE plan_id=? ORDER BY version DESC",
            (plan_id,),
        )
        return [self._timeline_payload(row) for row in rows]

    def _timeline_payload(self, timeline: dict[str, Any] | None) -> dict[str, Any] | None:
        if not timeline:
            return None
        payload = dict(timeline)
        payload["diff"] = json_loads(payload.pop("diff_json"), {})
        payload["snapshot"] = json_loads(payload.pop("snapshot_json"), {})
        return payload

    def _blackout_weeks(self, employee_id: str, effective_from: date) -> set[date]:
        rows = self.db.query(
            """
            SELECT start_datetime, end_datetime FROM schedule_signals
            WHERE employee_id=? AND signal_type='leave' AND approved=1 AND end_datetime>=?
            """,
            (employee_id, effective_from.isoformat()),
        )
        blackouts: set[date] = set()
        for row in rows:
            start = parse_date(row["start_datetime"])
            end = parse_date(row["end_datetime"])
            if not start or not end:
                continue
            day = max(start, effective_from)
            while day <= end:
                blackouts.add(week_start(day))
                day += timedelta(days=1)
        return blackouts

    def _prerequisites_intact(self, modules: list[dict[str, Any]]) -> bool:
        sequence = {module["module_id"]: int(module["sequence_no"]) for module in modules}
        for row in self.db.query("SELECT module_id, prerequisite_module_id FROM module_prerequisites"):
            if row["module_id"] in sequence and row["prerequisite_module_id"] in sequence:
                if sequence[row["prerequisite_module_id"]] > sequence[row["module_id"]]:
                    return False
        return True

    def _options(
        self,
        *,
        remaining_hours: float,
        hard_deadline: date | None,
        new_end: date,
        required_weekly: float | None,
        remaining: list[dict[str, Any]],
    ) -> list[str]:
        options: list[str] = []
        if hard_deadline and required_weekly:
            options.append(
                f"Increase weekly learning hours to {required_weekly} to meet the {hard_deadline.isoformat()} deadline."
            )
        options.append(f"Move the hard deadline to {new_end.isoformat()} and re-approve with the business sponsor.")
        options.append(
            "Descope or split the assignment: "
            + ", ".join(module["module_id"] for module in remaining[: max(1, len(remaining) // 2)])
            + "."
        )
        if hard_deadline:
            options.append(
                f"Keep the deadline and escalate a {remaining_hours:.1f}-hour capacity gap to the delivery manager."
            )
        return options
