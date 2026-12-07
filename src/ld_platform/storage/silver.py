from __future__ import annotations

from typing import Any

from pydantic import BaseModel

from ld_platform.db import Database
from ld_platform.models import (
    Appraisal,
    Assignment,
    AssignmentMilestone,
    Competency,
    CompetencyRequirement,
    Document,
    Employee,
    EmployeeSkill,
    Feedback360,
    InterviewFeedback,
    JobDescription,
    LearningModule,
    ModulePrerequisite,
    ProjectHistory,
    Resume,
    Role,
    RubricTemplate,
    ScheduleSignal,
    Week1Note,
    model_payload,
)

ENTITY_MODELS: dict[str, type[BaseModel]] = {
    "employee": Employee,
    "role": Role,
    "competency": Competency,
    "competency_requirement": CompetencyRequirement,
    "employee_skill": EmployeeSkill,
    "job_description": JobDescription,
    "resume": Resume,
    "interview_feedback": InterviewFeedback,
    "week1_note": Week1Note,
    "appraisal": Appraisal,
    "feedback_360": Feedback360,
    "project_history": ProjectHistory,
    "assignment": Assignment,
    "assignment_milestone": AssignmentMilestone,
    "learning_module": LearningModule,
    "module_prerequisite": ModulePrerequisite,
    "rubric_template": RubricTemplate,
    "schedule_signal": ScheduleSignal,
    "document": Document,
}

TABLE_NAMES = {
    "employee": "employees",
    "role": "roles",
    "competency": "competencies",
    "competency_requirement": "competency_requirements",
    "employee_skill": "employee_skills",
    "job_description": "job_descriptions",
    "resume": "resumes",
    "interview_feedback": "interview_feedback",
    "week1_note": "week1_notes",
    "appraisal": "appraisals",
    "feedback_360": "feedback_360",
    "project_history": "project_history",
    "assignment": "assignments",
    "assignment_milestone": "assignment_milestones",
    "learning_module": "learning_modules",
    "module_prerequisite": "module_prerequisites",
    "rubric_template": "rubric_templates",
    "schedule_signal": "schedule_signals",
    "document": "documents",
}


def _rename(data: dict[str, Any], mapping: dict[str, str]) -> dict[str, Any]:
    for source, target in mapping.items():
        if source in data:
            data[target] = data.pop(source)
    return data


class SilverWriter:
    def __init__(self, db: Database):
        self.db = db

    def write(self, entity_type: str, model: BaseModel) -> dict[str, Any]:
        table = TABLE_NAMES[entity_type]
        data = model_payload(model)

        if entity_type == "competency":
            data = _rename(data, {"level_descriptions": "level_descriptions_json"})
        elif entity_type == "job_description":
            data = _rename(data, {"competencies": "competencies_json"})
        elif entity_type == "interview_feedback":
            data = _rename(
                data,
                {
                    "strengths": "strengths_json",
                    "improvement_areas": "improvement_areas_json",
                    "ratings": "ratings_json",
                },
            )
        elif entity_type == "appraisal":
            data = _rename(data, {"ratings": "ratings_json"})
        elif entity_type == "feedback_360":
            data = _rename(
                data,
                {
                    "ratings": "ratings_json",
                    "strengths": "strengths_json",
                    "development_areas": "development_areas_json",
                },
            )
        elif entity_type == "project_history":
            data = _rename(data, {"tech_stack": "tech_stack_json"})
        elif entity_type == "assignment":
            data = _rename(data, {"current_stack": "current_stack_json", "target_stack": "target_stack_json"})
        elif entity_type == "learning_module":
            data = _rename(data, {"competencies_covered": "competencies_covered"})
        elif entity_type == "rubric_template":
            data = _rename(data, {"evidence_required": "evidence_required_json"})
            criteria = data.pop("criteria", [])
            self.db.insert(table, data)
            for criterion in criteria:
                criterion_data = dict(criterion)
                self.db.insert(
                    "rubric_criteria",
                    {
                        "rubric_id": model.rubric_id,
                        "criterion_id": criterion_data["criterion_id"],
                        "name": criterion_data["name"],
                        "weight": criterion_data["weight"],
                        "level_descriptors_json": criterion_data.get("level_descriptors", {}),
                    },
                )
            return data
        elif entity_type == "assignment_milestone":
            data["hard_deadline"] = int(bool(data.get("hard_deadline")))

        self.db.insert(table, data)
        return data
