from __future__ import annotations

from typing import Any

from ld_platform.db import Database
from ld_platform.utils import json_loads


def active_rubric(db: Database, module_id: str) -> dict[str, Any] | None:
    return db.query_one(
        """
        SELECT * FROM rubric_templates
        WHERE module_id=? AND status='active'
        ORDER BY effective_from DESC, version DESC LIMIT 1
        """,
        (module_id,),
    )


def rubric_with_criteria(db: Database, rubric_id: str) -> dict[str, Any] | None:
    rubric = db.query_one("SELECT * FROM rubric_templates WHERE rubric_id=?", (rubric_id,))
    if not rubric:
        return None
    criteria = db.query(
        "SELECT * FROM rubric_criteria WHERE rubric_id=? ORDER BY criterion_id",
        (rubric_id,),
    )
    rubric["criteria"] = criteria
    rubric["evidence_required"] = json_loads(rubric.pop("evidence_required_json"), [])
    return rubric


def score_evaluation(db: Database, rubric_id: str, scores: dict[str, float]) -> dict[str, Any]:
    rubric = rubric_with_criteria(db, rubric_id)
    if not rubric:
        raise ValueError(f"Unknown rubric: {rubric_id}")
    total = 0.0
    missing: list[str] = []
    for criterion in rubric["criteria"]:
        criterion_id = criterion["criterion_id"]
        if criterion_id not in scores:
            missing.append(criterion_id)
            continue
        score = float(scores[criterion_id])
        if not (1.0 <= score <= 5.0):
            raise ValueError(f"Score for {criterion_id} must be between 1 and 5")
        total += float(criterion["weight"]) * (score / 5.0)
    if missing:
        raise ValueError(f"Missing rubric scores: {', '.join(missing)}")
    passed = total >= float(rubric["pass_threshold"])
    return {
        "rubric_id": rubric_id,
        "total_score": round(total, 4),
        "pass_threshold": float(rubric["pass_threshold"]),
        "passed": passed,
        "criteria": rubric["criteria"],
    }
