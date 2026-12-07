from __future__ import annotations

from ld_platform.utils import json_loads


def test_quality_counts_and_reasons(seeded):
    summary = seeded.quality.quality_summary()
    assert summary["totals"]["PASS"] == 256
    assert summary["totals"]["QUARANTINE"] == 12
    reasons = {reason for row in summary["quarantine_reasons"] for reason in row["reason_codes"]}
    assert {
        "PII_EXPOSED",
        "FEEDBACK_CONFLICT",
        "SCHEMA_INVALID",
        "PREREQUISITE_CYCLE",
        "OUTDATED_VERSION",
        "LOW_EXTRACTION_CONFIDENCE",
    }.issubset(reasons)


def test_quarantined_records_do_not_reach_silver(seeded):
    assert seeded.db.query_one("SELECT * FROM documents WHERE doc_id='DOC-4099-LEAK'") is None
    assert seeded.db.query_one("SELECT * FROM employees WHERE employee_id='EMP-4098'") is None
    assert seeded.db.query_one("SELECT * FROM assignments WHERE assignment_id='ASG-4099-PII'") is None
    assert seeded.db.query_one("SELECT * FROM assignments WHERE assignment_id='ASG-4099-RETIRED'") is None
    assert seeded.db.query_one("SELECT * FROM week1_notes WHERE note_id='W1-4099-1'") is None
    assert seeded.db.query_one("SELECT * FROM learning_modules WHERE module_id='MOD-CYCLE-A'") is not None
    assert (
        seeded.db.query_one(
            "SELECT * FROM module_prerequisites WHERE module_id='MOD-CYCLE-C' AND prerequisite_module_id='MOD-CYCLE-A'"
        )
        is None
    )


def test_quarantine_preview_masks_pii(seeded):
    row = seeded.db.query_one(
        "SELECT * FROM quality_results WHERE source_record_id='DOC-4099-LEAK' AND status='QUARANTINE'"
    )
    assert row is not None
    details = json_loads(row["details_json"], {})
    preview = details.get("masked_preview", {})
    text = str(preview.get("text", ""))
    assert "[EMAIL]" in text or "[PHONE]" in text
    assert "aarav.sharma@" not in text


def test_bronze_preserves_raw_quarantine_record(seeded):
    row = seeded.db.query_one(
        "SELECT * FROM quarantine_records WHERE source_record_id='DOC-4099-LEAK'"
    )
    assert row is not None
    assert row["raw_record_uri"]
    assert seeded.settings.data_dir.joinpath("bronze").exists()
