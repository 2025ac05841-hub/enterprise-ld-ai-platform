from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field


class PipelineRunRequest(BaseModel):
    force_seed: bool = False
    include_events: bool = True
    as_of: date | None = None


class PlanApprovalRequest(BaseModel):
    comments: str = ""


class ProgressRequest(BaseModel):
    module_id: str
    completed_hours: float = Field(ge=0)


class EvaluationRequest(BaseModel):
    module_id: str
    scores: dict[str, float]
    evidence_uri: str | None = None
    comments: str = ""


class ScheduleEventRequest(BaseModel):
    employee_id: str
    plan_id: str
    effective_from: date
    weekly_learning_hours: float = Field(gt=0)
    reason: str
    hard_deadline: date | None = None


class TimelineDecisionRequest(BaseModel):
    comments: str = ""


class RollbackRequest(BaseModel):
    version: int = Field(ge=1)
    comments: str = ""


class DocumentSearchRequest(BaseModel):
    query: str
    employee_id: str | None = None
    n_results: int = Field(default=5, ge=1, le=20)
