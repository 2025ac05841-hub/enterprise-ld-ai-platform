from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from ld_platform.api.schemas import (
    DocumentSearchRequest,
    EvaluationRequest,
    PipelineRunRequest,
    PlanApprovalRequest,
    ProgressRequest,
    RollbackRequest,
    ScheduleEventRequest,
    TimelineDecisionRequest,
)
from ld_platform.models import ScheduleChangedEvent
from ld_platform.planning.rubrics import rubric_with_criteria
from ld_platform.services import ServiceContainer
from ld_platform.settings import Settings
from ld_platform.utils import json_loads


def create_app(settings: Settings | None = None) -> FastAPI:
    container = ServiceContainer(settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        container.ensure_bootstrapped()
        yield

    app = FastAPI(
        title="L&D Competency & Learning Plan Platform",
        version="1.0.0",
        description="Synthetic-data prototype for competency assessment, learning plans, rubrics and event-driven scheduling.",
        lifespan=lifespan,
    )
    app.state.container = container
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(PermissionError)
    async def permission_error_handler(request, exc: PermissionError):
        from fastapi.responses import JSONResponse

        return JSONResponse(status_code=403, content={"detail": str(exc)})

    @app.exception_handler(ValueError)
    async def value_error_handler(request, exc: ValueError):
        from fastapi.responses import JSONResponse

        return JSONResponse(status_code=400, content={"detail": str(exc)})

    def get_actor(
        x_actor_id: str | None = Header(default=None, alias="X-Actor-Id"),
        x_actor_role: str | None = Header(default=None, alias="X-Actor-Role"),
    ) -> dict[str, str]:
        actor_id = x_actor_id or container.settings.demo_actor_id
        role = container.rbac.normalize_role(x_actor_role or container.settings.demo_actor_role)
        if role not in container.rbac.roles:
            raise HTTPException(status_code=400, detail=f"Unknown role: {role}")
        return {"actor_id": actor_id, "role": role}

    def require(actor: dict[str, str], permission: str) -> None:
        if not container.rbac.can(actor["role"], permission):
            raise HTTPException(status_code=403, detail=f"Role {actor['role']} cannot perform {permission}")

    def require_plan(plan_id: str) -> dict[str, Any]:
        plan = container.plans.get_plan(plan_id)
        if not plan:
            raise HTTPException(status_code=404, detail=f"Unknown plan: {plan_id}")
        return plan

    def require_plan_access(plan: dict[str, Any], actor: dict[str, str]) -> None:
        if not container.rbac.can_view_plan(actor["role"], actor["actor_id"], plan):
            raise HTTPException(status_code=403, detail="Plan is not visible to this actor")

    def require_timeline(timeline_id: str) -> dict[str, Any]:
        timeline = container.schedules.get_timeline(timeline_id)
        if not timeline:
            raise HTTPException(status_code=404, detail=f"Unknown timeline: {timeline_id}")
        return timeline

    def document_role(role: str) -> str:
        return {"lnd_partner": "l_and_d", "administrator": "admin"}.get(role, role)

    def visible_employee_ids(actor: dict[str, str]) -> list[str]:
        role = actor["role"]
        if role in {"hr", "lnd_partner", "auditor", "administrator"}:
            return [row["employee_id"] for row in container.db.query("SELECT employee_id FROM employees ORDER BY employee_id")]
        if role == "manager":
            rows = container.db.query(
                "SELECT employee_id FROM employees WHERE manager_id=? OR employee_id=? ORDER BY employee_id",
                (actor["actor_id"], actor["actor_id"]),
            )
            return [row["employee_id"] for row in rows]
        return [actor["actor_id"]]

    @app.get("/health")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "employees": container.db.count("employees"),
            "plans": container.db.count("plans"),
            "documents": container.db.count("documents"),
            "vector_backend": "chromadb" if container.vector else "disabled",
            "vector_error": container._vector_error,
        }

    @app.post("/pipeline/run")
    def run_pipeline(request: PipelineRunRequest, actor: dict[str, str] = Depends(get_actor)) -> dict[str, Any]:
        require(actor, "can_manage_catalogue")
        return container.pipeline.run(
            force_seed=request.force_seed,
            as_of=request.as_of or container.settings.demo_as_of,
            include_events=request.include_events,
        )

    @app.get("/dashboard")
    def dashboard() -> dict[str, Any]:
        data = container.metrics.dashboard()
        data["vector_chunks"] = container.vector.count() if container.vector else 0
        data["fairness"] = container.fairness.report()
        return data

    @app.get("/employees")
    def list_employees(actor: dict[str, str] = Depends(get_actor)) -> list[dict[str, Any]]:
        return [container.rbac.employee_view(employee_id, actor["role"], actor["actor_id"]) for employee_id in visible_employee_ids(actor)]

    @app.get("/employees/{employee_id}")
    def get_employee(employee_id: str, actor: dict[str, str] = Depends(get_actor)) -> dict[str, Any]:
        return container.rbac.employee_view(employee_id, actor["role"], actor["actor_id"])

    @app.get("/employees/{employee_id}/features")
    def get_features(employee_id: str, actor: dict[str, str] = Depends(get_actor)) -> dict[str, Any]:
        if not container.rbac.can_view_employee(actor["role"], actor["actor_id"], employee_id):
            raise HTTPException(status_code=403, detail="Employee is not visible to this actor")
        return {
            "online": container.features.get_online(employee_id),
            "offline": container.features.get_offline(employee_id),
            "parity": container.features.parity_report(employee_id),
            "catalog": container.features.catalog(),
        }

    @app.get("/employees/{employee_id}/plans")
    def employee_plans(employee_id: str, actor: dict[str, str] = Depends(get_actor)) -> list[dict[str, Any]]:
        plans = container.plans.list_plans(employee_id)
        return [plan for plan in plans if container.rbac.can_view_plan(actor["role"], actor["actor_id"], plan)]

    @app.get("/plans")
    def list_plans(actor: dict[str, str] = Depends(get_actor)) -> list[dict[str, Any]]:
        plans = container.plans.list_plans()
        return [plan for plan in plans if container.rbac.can_view_plan(actor["role"], actor["actor_id"], plan)]

    @app.get("/plans/{plan_id}")
    def get_plan(plan_id: str, actor: dict[str, str] = Depends(get_actor)) -> dict[str, Any]:
        plan = require_plan(plan_id)
        require_plan_access(plan, actor)
        return container.rbac.plan_view(plan, actor["role"], actor["actor_id"])

    @app.post("/plans/{plan_id}/approve")
    def approve_plan(
        plan_id: str,
        request: PlanApprovalRequest,
        actor: dict[str, str] = Depends(get_actor),
    ) -> dict[str, Any]:
        require(actor, "can_approve_plan")
        plan = require_plan(plan_id)
        require_plan_access(plan, actor)
        return container.plans.approve_plan(plan_id, actor["actor_id"], actor["role"], request.comments)

    @app.post("/plans/{plan_id}/progress")
    def record_progress(
        plan_id: str,
        request: ProgressRequest,
        actor: dict[str, str] = Depends(get_actor),
    ) -> dict[str, Any]:
        if actor["role"] not in {"sme", "manager", "lnd_partner", "hr"}:
            raise HTTPException(status_code=403, detail="This role cannot record progress")
        plan = require_plan(plan_id)
        require_plan_access(plan, actor)
        return container.plans.mark_progress(
            plan_id,
            request.module_id,
            request.completed_hours,
            actor_id=actor["actor_id"],
            actor_role=actor["role"],
        )

    @app.post("/plans/{plan_id}/evaluate")
    def evaluate(
        plan_id: str,
        request: EvaluationRequest,
        actor: dict[str, str] = Depends(get_actor),
    ) -> dict[str, Any]:
        if actor["role"] not in {"sme", "manager", "lnd_partner", "hr"}:
            raise HTTPException(status_code=403, detail="This role cannot record evaluations")
        plan = require_plan(plan_id)
        require_plan_access(plan, actor)
        return container.plans.evaluate(
            plan_id,
            request.module_id,
            request.scores,
            reviewer_id=actor["actor_id"],
            reviewer_role=actor["role"],
            evidence_uri=request.evidence_uri,
            comments=request.comments,
        )

    @app.get("/plans/{plan_id}/timelines")
    def plan_timelines(plan_id: str, actor: dict[str, str] = Depends(get_actor)) -> list[dict[str, Any]]:
        plan = require_plan(plan_id)
        require_plan_access(plan, actor)
        return container.schedules.list_timelines(plan_id)

    @app.post("/plans/{plan_id}/rollback")
    def rollback_plan(
        plan_id: str,
        request: RollbackRequest,
        actor: dict[str, str] = Depends(get_actor),
    ) -> dict[str, Any]:
        require(actor, "can_approve_plan")
        plan = require_plan(plan_id)
        require_plan_access(plan, actor)
        return container.plans.rollback_plan(
            plan_id,
            request.version,
            actor_id=actor["actor_id"],
            actor_role=actor["role"],
            comments=request.comments,
        )

    @app.get("/plans/{plan_id}/versions")
    def plan_versions(plan_id: str, actor: dict[str, str] = Depends(get_actor)) -> dict[str, Any]:
        plan = require_plan(plan_id)
        require_plan_access(plan, actor)
        versions = container.db.query(
            "SELECT plan_id, version, reason, created_at FROM plan_versions WHERE plan_id=? ORDER BY version",
            (plan_id,),
        )
        return {
            "versions": versions,
            "integrity": [container.versions.snapshot_integrity(plan_id, row["version"]) for row in versions],
        }

    @app.get("/timelines")
    def list_timelines(
        approval_status: str | None = Query(default=None),
        actor: dict[str, str] = Depends(get_actor),
    ) -> list[dict[str, Any]]:
        sql = "SELECT timeline_id FROM timeline_versions"
        params: list[Any] = []
        if approval_status:
            sql += " WHERE approval_status=?"
            params.append(approval_status)
        sql += " ORDER BY created_at DESC"
        result = []
        for row in container.db.query(sql, tuple(params)):
            timeline = container.schedules.get_timeline(row["timeline_id"])
            plan = container.plans.get_plan(timeline["plan_id"])
            if plan and container.rbac.can_view_plan(actor["role"], actor["actor_id"], plan):
                result.append(timeline)
        return result

    @app.post("/schedules/retry")
    def retry_schedule_events(actor: dict[str, str] = Depends(get_actor)) -> list[dict[str, Any]]:
        require(actor, "can_manage_catalogue")
        return container.schedules.retry_failed_events()

    @app.post("/schedules/events")
    def emit_schedule_event(
        request: ScheduleEventRequest,
        actor: dict[str, str] = Depends(get_actor),
    ) -> dict[str, Any]:
        require(actor, "can_approve_plan")
        plan = require_plan(request.plan_id)
        require_plan_access(plan, actor)
        event = ScheduleChangedEvent(
            employee_id=request.employee_id,
            plan_id=request.plan_id,
            effective_from=request.effective_from,
            weekly_learning_hours=request.weekly_learning_hours,
            reason=request.reason,
            hard_deadline=request.hard_deadline,
        )
        return container.schedules.emit(event, actor_id=actor["actor_id"], actor_role=actor["role"])

    @app.get("/timelines/{timeline_id}")
    def get_timeline(timeline_id: str, actor: dict[str, str] = Depends(get_actor)) -> dict[str, Any]:
        timeline = require_timeline(timeline_id)
        plan = require_plan(timeline["plan_id"])
        require_plan_access(plan, actor)
        return timeline

    @app.post("/timelines/{timeline_id}/approve")
    def approve_timeline(
        timeline_id: str,
        request: TimelineDecisionRequest,
        actor: dict[str, str] = Depends(get_actor),
    ) -> dict[str, Any]:
        require(actor, "can_approve_plan")
        timeline = require_timeline(timeline_id)
        require_plan_access(require_plan(timeline["plan_id"]), actor)
        return container.schedules.approve_timeline(
            timeline_id, actor["actor_id"], actor["role"], request.comments
        )

    @app.post("/timelines/{timeline_id}/reject")
    def reject_timeline(
        timeline_id: str,
        request: TimelineDecisionRequest,
        actor: dict[str, str] = Depends(get_actor),
    ) -> dict[str, Any]:
        require(actor, "can_approve_plan")
        timeline = require_timeline(timeline_id)
        require_plan_access(require_plan(timeline["plan_id"]), actor)
        return container.schedules.reject_timeline(
            timeline_id, actor["actor_id"], actor["role"], request.comments
        )

    @app.get("/quality/summary")
    def quality_summary() -> dict[str, Any]:
        return container.quality.quality_summary()

    @app.get("/quality/quarantine")
    def quality_quarantine(actor: dict[str, str] = Depends(get_actor)) -> list[dict[str, Any]]:
        require(actor, "can_view_quarantine")
        rows = container.db.query("SELECT * FROM quarantine_records ORDER BY detected_at DESC")
        result = []
        for row in rows:
            row["failed_gate_ids"] = json_loads(row.pop("failed_gate_ids_json"), [])
            row["reason_codes"] = json_loads(row.pop("reason_codes_json"), [])
            result.append(container.rbac.quarantine_view(row, actor["role"]))
        return result

    @app.post("/documents/search")
    def search_documents(
        request: DocumentSearchRequest,
        actor: dict[str, str] = Depends(get_actor),
    ) -> list[dict[str, Any]]:
        employee_id = request.employee_id or actor["actor_id"]
        if not container.rbac.can_view_employee(actor["role"], actor["actor_id"], employee_id):
            raise HTTPException(status_code=403, detail="Employee is not visible to this actor")
        return container.documents.search(
            request.query,
            role=document_role(actor["role"]),
            employee_id=employee_id,
            n_results=request.n_results,
        )

    @app.get("/governance/fairness")
    def fairness(actor: dict[str, str] = Depends(get_actor)) -> dict[str, Any]:
        require(actor, "can_view_all_plans")
        return container.fairness.report()

    @app.get("/governance/rbac")
    def rbac_matrix(actor: dict[str, str] = Depends(get_actor)) -> dict[str, Any]:
        require(actor, "can_view_audit")
        return {"roles": container.rbac.roles, "effective_role": actor["role"]}

    @app.get("/observability/metrics")
    def metrics() -> dict[str, Any]:
        data = container.metrics.dashboard()
        data["vector_chunks"] = container.vector.count() if container.vector else 0
        return data

    @app.get("/observability/drift")
    def drift(actor: dict[str, str] = Depends(get_actor)) -> list[dict[str, Any]]:
        require(actor, "can_view_all_plans")
        return container.drift.latest()

    @app.get("/versions/manifest")
    def version_manifest(actor: dict[str, str] = Depends(get_actor)) -> dict[str, Any]:
        require(actor, "can_view_audit")
        return container.versions.manifest()

    @app.get("/versions/plans/{plan_id}/integrity")
    def plan_integrity(plan_id: str, actor: dict[str, str] = Depends(get_actor)) -> dict[str, Any]:
        plan = require_plan(plan_id)
        require_plan_access(plan, actor)
        return container.versions.snapshot_integrity(plan_id)

    @app.get("/audit/events")
    def audit_events(
        limit: int = Query(default=100, ge=1, le=500),
        actor: dict[str, str] = Depends(get_actor),
    ) -> list[dict[str, Any]]:
        require(actor, "can_view_audit")
        return [container.rbac.audit_view(event, actor["role"]) for event in container.audit.list_events(limit)]

    @app.get("/catalogue/modules")
    def catalogue_modules() -> dict[str, Any]:
        modules = container.db.query(
            "SELECT * FROM learning_modules WHERE status='active' ORDER BY track, module_id"
        )
        prerequisites = container.db.query(
            "SELECT module_id, prerequisite_module_id FROM module_prerequisites ORDER BY module_id"
        )
        for module in modules:
            module["competencies_covered"] = json_loads(module.get("competencies_covered"), [])
        return {"modules": modules, "prerequisites": prerequisites}

    @app.get("/catalogue/rubrics")
    def catalogue_rubrics() -> list[dict[str, Any]]:
        rows = container.db.query("SELECT rubric_id FROM rubric_templates WHERE status='active' ORDER BY rubric_id")
        return [rubric_with_criteria(container.db, row["rubric_id"]) for row in rows]

    @app.get("/demo/cases")
    def demo_cases() -> list[dict[str, Any]]:
        cases = []
        for employee_id in ("EMP-1001", "EMP-2045", "EMP-3077"):
            employee = container.db.query_one("SELECT * FROM employees WHERE employee_id=?", (employee_id,))
            plans = container.plans.list_plans(employee_id)
            plan = container.plans.get_plan(plans[0]["plan_id"]) if plans else None
            timelines = container.schedules.list_timelines(plan["plan_id"]) if plan else []
            cases.append(
                {
                    "employee": employee,
                    "plan": plan,
                    "timelines": timelines,
                    "features": container.feature_engine.compute(employee_id),
                }
            )
        return cases

    @app.post("/demo/reset")
    def demo_reset(actor: dict[str, str] = Depends(get_actor)) -> dict[str, Any]:
        if actor["role"] not in {"administrator", "lnd_partner"}:
            raise HTTPException(status_code=403, detail="Only administrator or L&D can reset the demo")
        return container.pipeline.run(force_seed=True, as_of=container.settings.demo_as_of, include_events=True)

    return app


app = create_app()
