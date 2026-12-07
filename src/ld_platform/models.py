from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="allow", str_strip_whitespace=True)


class Employee(StrictModel):
    employee_id: str
    full_name: str
    work_email: str
    phone: str | None = None
    date_of_birth: date | None = None
    gender: str | None = None
    location: str | None = None
    timezone: str | None = None
    department: str
    job_family: str
    job_level: str
    current_role_id: str
    manager_id: str
    employment_type: str
    joining_date: date
    status: str
    shift_pattern_id: str | None = None
    consent_flags: dict[str, bool] = Field(default_factory=dict)
    source_system: str = "synthetic"
    source_record_id: str | None = None
    ingested_at: datetime | None = None
    record_version: int = 1

    @field_validator("work_email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        if not EMAIL_RE.match(value):
            raise ValueError("work_email must be a valid email address")
        return value


class Role(StrictModel):
    role_id: str
    title: str
    job_family: str
    level: str
    status: str = "active"


class Competency(StrictModel):
    competency_id: str
    name: str
    category: str
    level_descriptions: dict[str, str] = Field(default_factory=dict)


class CompetencyRequirement(StrictModel):
    role_id: str
    competency_id: str
    required_level: int = Field(ge=1, le=5)
    weight: float = Field(gt=0, le=1)
    version: str = "1.0"
    effective_from: date


class EmployeeSkill(StrictModel):
    employee_id: str
    competency_id: str
    current_level: int = Field(ge=0, le=5)
    evidence_source: str
    as_of: date
    confidence: float = Field(ge=0, le=1, default=0.7)


class JobDescription(StrictModel):
    jd_id: str
    role_id: str
    title: str
    version: str
    effective_from: date
    effective_to: date | None = None
    status: str = "active"
    owner: str
    document_uri: str | None = None
    text: str
    competencies: list[dict[str, Any]] = Field(default_factory=list)
    checksum: str | None = None
    source_system: str = "synthetic"
    source_record_id: str | None = None
    ingested_at: datetime | None = None


class Resume(StrictModel):
    resume_id: str
    employee_id: str
    document_id: str
    source_file: str
    parsed_text: str
    parsed_json: dict[str, Any] = Field(default_factory=dict)
    years_experience: float = 0.0
    extraction_confidence: float = Field(ge=0, le=1, default=0.8)
    checksum: str | None = None
    submitted_at: datetime | None = None
    ingested_at: datetime | None = None


class InterviewFeedback(StrictModel):
    feedback_id: str
    employee_id: str
    interview_id: str
    round: str
    interviewer_role: str
    overall_recommendation: str
    strengths: list[str] = Field(default_factory=list)
    improvement_areas: list[str] = Field(default_factory=list)
    ratings: dict[str, float] = Field(default_factory=dict)
    comments: str = ""
    submitted_at: datetime
    ingested_at: datetime | None = None


class Week1Note(StrictModel):
    note_id: str
    employee_id: str
    author_role: str
    observed_date: date
    category: str
    note_text: str
    linked_jd_id: str | None = None
    reconciliation_status: str = "confirmed"
    confidence: float = Field(ge=0, le=1, default=0.7)
    ingested_at: datetime | None = None


class Appraisal(StrictModel):
    appraisal_id: str
    employee_id: str
    cycle: str
    reviewer_id: str
    ratings: dict[str, float] = Field(default_factory=dict)
    summary: str
    promotion_recommendation: str | None = None
    effective_date: date
    ingested_at: datetime | None = None


class Feedback360(StrictModel):
    feedback_id: str
    employee_id: str
    reviewer_type: str
    relationship: str
    ratings: dict[str, float] = Field(default_factory=dict)
    strengths: list[str] = Field(default_factory=list)
    development_areas: list[str] = Field(default_factory=list)
    comments: str = ""
    submitted_at: datetime


class ProjectHistory(StrictModel):
    project_id: str
    employee_id: str
    project_name: str
    role: str
    start_date: date
    end_date: date | None = None
    tech_stack: list[str] = Field(default_factory=list)
    delivery_outcome: str
    complexity: str
    evidence_uri: str | None = None
    ingested_at: datetime | None = None


class Assignment(StrictModel):
    assignment_id: str
    employee_id: str
    type: str
    title: str
    brief_text: str
    current_stack: list[str] = Field(default_factory=list)
    target_stack: list[str] = Field(default_factory=list)
    start_date: date
    end_date: date | None = None
    manager_id: str
    urgency: str = "normal"
    target_jd_id: str | None = None
    status: str = "active"
    ingested_at: datetime | None = None


class AssignmentMilestone(StrictModel):
    milestone_id: str
    assignment_id: str
    name: str
    due_datetime: datetime
    type: str
    hard_deadline: bool = False


class LearningModule(StrictModel):
    module_id: str
    title: str
    description: str
    provider: str
    duration_hours: float = Field(gt=0)
    level: str
    competencies_covered: list[str] = Field(default_factory=list)
    delivery_mode: str = "self_paced"
    language: str = "en"
    version: str = "2.0"
    status: str = "active"
    effective_from: date
    track: str


class ModulePrerequisite(StrictModel):
    module_id: str
    prerequisite_module_id: str
    type: str = "hard"


class RubricCriterion(StrictModel):
    criterion_id: str
    name: str
    weight: float = Field(gt=0, le=1)
    level_descriptors: dict[str, str] = Field(default_factory=dict)


class RubricTemplate(StrictModel):
    rubric_id: str
    module_id: str
    version: str
    task_type: str
    task_description: str
    pass_threshold: float = Field(ge=0, le=1)
    reviewer_role: str
    evidence_required: list[str] = Field(default_factory=list)
    criteria: list[RubricCriterion] = Field(default_factory=list)
    effective_from: date
    status: str = "active"


class ScheduleSignal(StrictModel):
    signal_id: str
    employee_id: str
    signal_type: str
    start_datetime: datetime
    end_datetime: datetime
    weekly_hours_override: float | None = Field(default=None, ge=0, le=40)
    impact_factor: float | None = Field(default=None, ge=0, le=1)
    source_system: str
    approved: bool = True
    version: str = "1.0"
    ingested_at: datetime | None = None


class Document(StrictModel):
    doc_id: str
    doc_type: str
    employee_id: str | None = None
    title: str
    text: str
    version: str = "1.0"
    effective_date: date | None = None
    access_class: str = "internal"
    checksum: str | None = None
    ingested_at: datetime | None = None


class ScheduleChangedEvent(StrictModel):
    employee_id: str
    plan_id: str
    effective_from: date
    weekly_learning_hours: float = Field(ge=0, le=40)
    reason: str
    hard_deadline: date | None = None
    source: str = "manager"


class PlanApprovalRequest(StrictModel):
    approver_id: str
    role: str = "manager"
    comments: str = ""


class EvaluationScoreRequest(StrictModel):
    scores: dict[str, float]
    evidence_uri: str | None = None
    reviewer_id: str
    comments: str = ""


class IngestionBatch(StrictModel):
    employees: list[Employee] = Field(default_factory=list)
    roles: list[Role] = Field(default_factory=list)
    competencies: list[Competency] = Field(default_factory=list)
    competency_requirements: list[CompetencyRequirement] = Field(default_factory=list)
    employee_skills: list[EmployeeSkill] = Field(default_factory=list)
    job_descriptions: list[JobDescription] = Field(default_factory=list)
    resumes: list[Resume] = Field(default_factory=list)
    interview_feedback: list[InterviewFeedback] = Field(default_factory=list)
    week1_notes: list[Week1Note] = Field(default_factory=list)
    appraisals: list[Appraisal] = Field(default_factory=list)
    feedback_360: list[Feedback360] = Field(default_factory=list)
    project_history: list[ProjectHistory] = Field(default_factory=list)
    assignments: list[Assignment] = Field(default_factory=list)
    assignment_milestones: list[AssignmentMilestone] = Field(default_factory=list)
    learning_modules: list[LearningModule] = Field(default_factory=list)
    module_prerequisites: list[ModulePrerequisite] = Field(default_factory=list)
    rubric_templates: list[RubricTemplate] = Field(default_factory=list)
    schedule_signals: list[ScheduleSignal] = Field(default_factory=list)
    documents: list[Document] = Field(default_factory=list)


def model_payload(model: BaseModel) -> dict[str, Any]:
    return model.model_dump(mode="json")
