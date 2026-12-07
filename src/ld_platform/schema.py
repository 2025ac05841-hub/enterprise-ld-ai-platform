from __future__ import annotations

SCHEMA_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS employees (
        employee_id TEXT PRIMARY KEY,
        full_name TEXT NOT NULL,
        work_email TEXT,
        phone TEXT,
        date_of_birth TEXT,
        gender TEXT,
        location TEXT,
        timezone TEXT,
        department TEXT,
        job_family TEXT,
        job_level TEXT,
        current_role_id TEXT,
        manager_id TEXT,
        employment_type TEXT,
        joining_date TEXT,
        status TEXT,
        shift_pattern_id TEXT,
        consent_flags TEXT,
        source_system TEXT,
        source_record_id TEXT,
        ingested_at TEXT,
        record_version INTEGER DEFAULT 1
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS roles (
        role_id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        job_family TEXT,
        level TEXT,
        status TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS job_descriptions (
        jd_id TEXT PRIMARY KEY,
        role_id TEXT,
        title TEXT,
        version TEXT,
        effective_from TEXT,
        effective_to TEXT,
        status TEXT,
        owner TEXT,
        document_uri TEXT,
        text TEXT,
        competencies_json TEXT,
        checksum TEXT,
        source_system TEXT,
        source_record_id TEXT,
        ingested_at TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS competencies (
        competency_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        category TEXT,
        level_descriptions_json TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS competency_requirements (
        role_id TEXT,
        competency_id TEXT,
        required_level INTEGER,
        weight REAL,
        version TEXT,
        effective_from TEXT,
        PRIMARY KEY (role_id, competency_id, version)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS employee_skills (
        employee_id TEXT,
        competency_id TEXT,
        current_level INTEGER,
        evidence_source TEXT,
        as_of TEXT,
        confidence REAL,
        PRIMARY KEY (employee_id, competency_id, as_of)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS resumes (
        resume_id TEXT PRIMARY KEY,
        employee_id TEXT,
        document_id TEXT,
        source_file TEXT,
        parsed_text TEXT,
        parsed_json TEXT,
        years_experience REAL,
        extraction_confidence REAL,
        checksum TEXT,
        submitted_at TEXT,
        ingested_at TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS interview_feedback (
        feedback_id TEXT PRIMARY KEY,
        employee_id TEXT,
        interview_id TEXT,
        round TEXT,
        interviewer_role TEXT,
        overall_recommendation TEXT,
        strengths_json TEXT,
        improvement_areas_json TEXT,
        ratings_json TEXT,
        comments TEXT,
        submitted_at TEXT,
        ingested_at TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS week1_notes (
        note_id TEXT PRIMARY KEY,
        employee_id TEXT,
        author_role TEXT,
        observed_date TEXT,
        category TEXT,
        note_text TEXT,
        linked_jd_id TEXT,
        reconciliation_status TEXT,
        confidence REAL,
        ingested_at TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS appraisals (
        appraisal_id TEXT PRIMARY KEY,
        employee_id TEXT,
        cycle TEXT,
        reviewer_id TEXT,
        ratings_json TEXT,
        summary TEXT,
        promotion_recommendation TEXT,
        effective_date TEXT,
        ingested_at TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS feedback_360 (
        feedback_id TEXT PRIMARY KEY,
        employee_id TEXT,
        reviewer_type TEXT,
        relationship TEXT,
        ratings_json TEXT,
        strengths_json TEXT,
        development_areas_json TEXT,
        comments TEXT,
        submitted_at TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS project_history (
        project_id TEXT PRIMARY KEY,
        employee_id TEXT,
        project_name TEXT,
        role TEXT,
        start_date TEXT,
        end_date TEXT,
        tech_stack_json TEXT,
        delivery_outcome TEXT,
        complexity TEXT,
        evidence_uri TEXT,
        ingested_at TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS assignments (
        assignment_id TEXT PRIMARY KEY,
        employee_id TEXT,
        type TEXT,
        title TEXT,
        brief_text TEXT,
        current_stack_json TEXT,
        target_stack_json TEXT,
        start_date TEXT,
        end_date TEXT,
        manager_id TEXT,
        urgency TEXT,
        target_jd_id TEXT,
        status TEXT,
        ingested_at TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS assignment_milestones (
        milestone_id TEXT PRIMARY KEY,
        assignment_id TEXT,
        name TEXT,
        due_datetime TEXT,
        type TEXT,
        hard_deadline INTEGER DEFAULT 0
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS learning_modules (
        module_id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        description TEXT,
        provider TEXT,
        duration_hours REAL,
        level TEXT,
        competencies_covered TEXT,
        delivery_mode TEXT,
        language TEXT,
        version TEXT,
        status TEXT,
        effective_from TEXT,
        track TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS module_prerequisites (
        module_id TEXT,
        prerequisite_module_id TEXT,
        type TEXT,
        PRIMARY KEY (module_id, prerequisite_module_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS rubric_templates (
        rubric_id TEXT PRIMARY KEY,
        module_id TEXT,
        version TEXT,
        task_type TEXT,
        task_description TEXT,
        pass_threshold REAL,
        reviewer_role TEXT,
        evidence_required_json TEXT,
        effective_from TEXT,
        status TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS rubric_criteria (
        rubric_id TEXT,
        criterion_id TEXT,
        name TEXT,
        weight REAL,
        level_descriptors_json TEXT,
        PRIMARY KEY (rubric_id, criterion_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS schedule_signals (
        signal_id TEXT PRIMARY KEY,
        employee_id TEXT,
        signal_type TEXT,
        start_datetime TEXT,
        end_datetime TEXT,
        weekly_hours_override REAL,
        impact_factor REAL,
        source_system TEXT,
        approved INTEGER DEFAULT 1,
        version TEXT,
        ingested_at TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS documents (
        doc_id TEXT PRIMARY KEY,
        doc_type TEXT,
        employee_id TEXT,
        title TEXT,
        text TEXT,
        version TEXT,
        effective_date TEXT,
        access_class TEXT,
        checksum TEXT,
        ingested_at TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS plans (
        plan_id TEXT PRIMARY KEY,
        employee_id TEXT,
        track TEXT,
        plan_version INTEGER DEFAULT 1,
        status TEXT,
        target_role_id TEXT,
        target_jd_id TEXT,
        assignment_id TEXT,
        created_at TEXT,
        created_by TEXT,
        based_on_json TEXT,
        approval_id TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS plan_modules (
        plan_id TEXT,
        module_id TEXT,
        sequence_no INTEGER,
        planned_start TEXT,
        planned_end TEXT,
        planned_hours REAL,
        rubric_id TEXT,
        reviewer_role TEXT,
        status TEXT,
        completed_hours REAL DEFAULT 0,
        gap_coverage_json TEXT,
        PRIMARY KEY (plan_id, module_id),
        UNIQUE (plan_id, sequence_no)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS plan_versions (
        plan_id TEXT,
        version INTEGER,
        snapshot_json TEXT,
        created_at TEXT,
        reason TEXT,
        PRIMARY KEY (plan_id, version)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS timeline_versions (
        timeline_id TEXT PRIMARY KEY,
        plan_id TEXT,
        version INTEGER,
        reason_code TEXT,
        source_event_id TEXT,
        effective_from TEXT,
        diff_json TEXT,
        snapshot_json TEXT,
        approval_status TEXT,
        created_at TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS evaluations (
        evaluation_id TEXT PRIMARY KEY,
        plan_id TEXT,
        module_id TEXT,
        rubric_id TEXT,
        reviewer_role TEXT,
        scheduled_at TEXT,
        completed_at TEXT,
        scores_json TEXT,
        total_score REAL,
        passed INTEGER,
        evidence_uri TEXT,
        sign_off_json TEXT,
        status TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS approvals (
        approval_id TEXT PRIMARY KEY,
        entity_type TEXT,
        entity_id TEXT,
        approver_id TEXT,
        role TEXT,
        decision TEXT,
        comments TEXT,
        decided_at TEXT,
        version INTEGER
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS quarantine_records (
        quarantine_id TEXT PRIMARY KEY,
        source_system TEXT,
        source_record_id TEXT,
        raw_record_uri TEXT,
        record_hash TEXT,
        entity_type TEXT,
        failed_gate_ids_json TEXT,
        reason_codes_json TEXT,
        severity TEXT,
        detected_at TEXT,
        status TEXT,
        assigned_to TEXT,
        resolution_notes TEXT,
        resolved_at TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS audit_events (
        event_id TEXT PRIMARY KEY,
        timestamp TEXT,
        correlation_id TEXT,
        actor_id TEXT,
        actor_role TEXT,
        action TEXT,
        entity_type TEXT,
        entity_id TEXT,
        purpose TEXT,
        before_hash TEXT,
        after_hash TEXT,
        outcome TEXT,
        details_json TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS dataset_versions (
        dataset_name TEXT,
        version TEXT,
        snapshot_uri TEXT,
        row_counts_json TEXT,
        schema_hash TEXT,
        code_git_sha TEXT,
        upstream_versions_json TEXT,
        created_at TEXT,
        status TEXT,
        PRIMARY KEY (dataset_name, version)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS feature_definitions (
        feature_name TEXT,
        feature_version TEXT,
        entity TEXT,
        dtype TEXT,
        description TEXT,
        source_tables_json TEXT,
        formula TEXT,
        as_of_policy TEXT,
        freshness_sla TEXT,
        owner TEXT,
        leakage_risk TEXT,
        fairness_sensitivity TEXT,
        used_in_inference INTEGER,
        status TEXT,
        PRIMARY KEY (feature_name, feature_version)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS feature_online (
        employee_id TEXT,
        feature_name TEXT,
        feature_version TEXT,
        value_json TEXT,
        computed_at TEXT,
        as_of TEXT,
        PRIMARY KEY (employee_id, feature_name, feature_version)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS event_outbox (
        event_id TEXT PRIMARY KEY,
        event_type TEXT,
        event_version TEXT,
        aggregate_id TEXT,
        payload_json TEXT,
        occurred_at TEXT,
        idempotency_key TEXT UNIQUE,
        status TEXT,
        retry_count INTEGER DEFAULT 0,
        processed_at TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS drift_metrics (
        metric_id TEXT PRIMARY KEY,
        feature_name TEXT,
        window_start TEXT,
        window_end TEXT,
        statistic TEXT,
        value REAL,
        threshold REAL,
        status TEXT,
        detected_at TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS run_logs (
        run_id TEXT,
        stage TEXT,
        attempt INTEGER,
        status TEXT,
        started_at TEXT,
        finished_at TEXT,
        duration_ms INTEGER,
        rows_in INTEGER,
        rows_out INTEGER,
        quarantine_count INTEGER,
        error_code TEXT,
        message TEXT,
        correlation_id TEXT,
        PRIMARY KEY (run_id, stage, attempt)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS quality_results (
        result_id TEXT PRIMARY KEY,
        entity_type TEXT,
        source_record_id TEXT,
        status TEXT,
        failed_gate_ids_json TEXT,
        reason_codes_json TEXT,
        details_json TEXT,
        detected_at TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS rule_versions (
        rule_name TEXT,
        version TEXT,
        content_hash TEXT,
        created_at TEXT,
        status TEXT,
        PRIMARY KEY (rule_name, version)
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_employees_dept ON employees(department)",
    "CREATE INDEX IF NOT EXISTS idx_employees_manager ON employees(manager_id)",
    "CREATE INDEX IF NOT EXISTS idx_resumes_employee ON resumes(employee_id)",
    "CREATE INDEX IF NOT EXISTS idx_interviews_employee ON interview_feedback(employee_id)",
    "CREATE INDEX IF NOT EXISTS idx_week1_employee ON week1_notes(employee_id)",
    "CREATE INDEX IF NOT EXISTS idx_appraisals_employee ON appraisals(employee_id)",
    "CREATE INDEX IF NOT EXISTS idx_projects_employee ON project_history(employee_id)",
    "CREATE INDEX IF NOT EXISTS idx_assignments_employee ON assignments(employee_id)",
    "CREATE INDEX IF NOT EXISTS idx_schedule_employee ON schedule_signals(employee_id)",
    "CREATE INDEX IF NOT EXISTS idx_plans_employee ON plans(employee_id)",
    "CREATE INDEX IF NOT EXISTS idx_evaluations_plan ON evaluations(plan_id)",
    "CREATE INDEX IF NOT EXISTS idx_audit_entity ON audit_events(entity_type, entity_id)",
    "CREATE INDEX IF NOT EXISTS idx_quarantine_status ON quarantine_records(status)",
    "CREATE INDEX IF NOT EXISTS idx_outbox_status ON event_outbox(status)",
]
