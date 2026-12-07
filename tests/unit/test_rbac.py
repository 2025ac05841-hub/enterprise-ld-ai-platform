from __future__ import annotations

import pytest

from ld_platform.governance.rbac import mask_email


def test_employee_can_only_view_own_plan(seeded):
    assert seeded.rbac.can_view_plan("employee", "EMP-1001", {"employee_id": "EMP-1001"})
    assert not seeded.rbac.can_view_plan("employee", "EMP-1001", {"employee_id": "EMP-2045"})
    with pytest.raises(PermissionError):
        seeded.rbac.employee_view("EMP-2045", "employee", "EMP-1001")


def test_manager_can_view_team(seeded):
    employee = seeded.db.query_one("SELECT * FROM employees WHERE employee_id='EMP-1001'")
    manager_id = employee["manager_id"]
    assert seeded.rbac.can_view_employee("manager", manager_id, "EMP-1001")
    assert seeded.rbac.can_view_employee("manager", manager_id, manager_id)
    assert not seeded.rbac.can_view_employee("manager", "EMP-9999", "EMP-1001")


def test_lnd_view_masks_pii(seeded):
    employee = seeded.rbac.employee_view("EMP-1001", "lnd_partner", "EMP-7001")
    assert employee["work_email"] is None or "***" in employee["work_email"]
    assert employee["phone"] in {None, "***"} or "***" in (employee["phone"] or "")
    own = seeded.rbac.employee_view("EMP-1001", "employee", "EMP-1001")
    assert own["employee_id"] == "EMP-1001"


def test_quarantine_and_audit_access(seeded):
    record = seeded.db.query_one("SELECT * FROM quarantine_records LIMIT 1")
    with pytest.raises(PermissionError):
        seeded.rbac.quarantine_view(record, "employee")
    masked = seeded.rbac.quarantine_view(record, "data_steward")
    assert "raw_payload_json" not in masked
    auditor = seeded.rbac.quarantine_view(record, "auditor")
    assert "raw_payload_json" not in auditor
    event = seeded.audit.list_events(1)[0]
    with pytest.raises(PermissionError):
        seeded.rbac.audit_view(event, "employee")
    masked_event = seeded.rbac.audit_view(event, "data_steward")
    assert masked_event["details_json"] == "[masked]"
    full_event = seeded.rbac.audit_view(event, "auditor")
    assert full_event["details_json"] != "[masked]"


def test_mask_email():
    assert mask_email("aarav.sharma@example.com") == "a***@example.com"
    assert mask_email(None) is None
