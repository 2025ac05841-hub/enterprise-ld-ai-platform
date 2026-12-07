from __future__ import annotations

from datetime import date, datetime, timezone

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
    IngestionBatch,
    InterviewFeedback,
    JobDescription,
    LearningModule,
    ModulePrerequisite,
    ProjectHistory,
    Resume,
    Role,
    RubricCriterion,
    RubricTemplate,
    ScheduleSignal,
    Week1Note,
)
from ld_platform.utils import sha256_text


def _dt(value: str) -> datetime:
    return datetime.fromisoformat(value).replace(tzinfo=timezone.utc)


def _roles() -> list[Role]:
    return [
        Role(role_id="ROLE-SE1", title="Software Engineer I", job_family="Software Engineering", level="L2"),
        Role(role_id="ROLE-SE2", title="Software Engineer II", job_family="Software Engineering", level="L3"),
        Role(role_id="ROLE-SSA", title="Senior Software Architect", job_family="Software Engineering", level="L5"),
        Role(role_id="ROLE-DE", title="Data Engineer", job_family="Data Engineering", level="L3"),
        Role(role_id="ROLE-MGR", title="Engineering Manager", job_family="Engineering Management", level="L4"),
        Role(role_id="ROLE-HR", title="People Partner", job_family="People", level="L4"),
        Role(role_id="ROLE-LND", title="L&D Partner", job_family="People", level="L4"),
        Role(role_id="ROLE-AUD", title="Compliance Auditor", job_family="Risk", level="L4"),
        Role(role_id="ROLE-VP", title="VP Engineering", job_family="Engineering Management", level="L7"),
    ]


def _competencies() -> list[Competency]:
    names = {
        "C-JAVA": ("Java", "engineering"),
        "C-SPRING": ("Spring Boot", "engineering"),
        "C-KAFKA": ("Kafka", "engineering"),
        "C-AWS": ("AWS", "cloud"),
        "C-TESTING": ("Testing and Quality", "engineering"),
        "C-SECURITY": ("Secure Coding", "security"),
        "C-OBSERVABILITY": ("Observability", "operations"),
        "C-DOMAIN": ("Payments Domain", "domain"),
        "C-ARCH": ("Solution Architecture", "architecture"),
        "C-LEAD": ("Technical Leadership", "leadership"),
        "C-COMM": ("Executive Communication", "communication"),
        "C-MENTOR": ("Mentoring and Feedback", "leadership"),
        "C-FIN": ("Engineering Finance", "business"),
        "C-DELIVERY": ("Delivery Planning", "delivery"),
        "C-GOV": ("Architecture Governance", "governance"),
        "C-AZURE": ("Azure Data Platform", "cloud"),
        "C-ADF": ("Azure Data Factory", "data"),
        "C-DBRICKS": ("Databricks", "data"),
        "C-SYNAPSE": ("Azure Synapse", "data"),
        "C-PBI": ("Power BI", "analytics"),
        "C-POC": ("PoC Delivery", "delivery"),
    }
    return [
        Competency(
            competency_id=competency_id,
            name=name,
            category=category,
            level_descriptions={
                "1": "Awareness",
                "2": "Guided application",
                "3": "Independent application",
                "4": "Leads and coaches",
                "5": "Organisation reference",
            },
        )
        for competency_id, (name, category) in names.items()
    ]


def _requirements() -> list[CompetencyRequirement]:
    specs = {
        "ROLE-SE1": ("2.0", [("C-JAVA", 3, 0.20), ("C-SPRING", 3, 0.20), ("C-TESTING", 3, 0.15), ("C-SECURITY", 2, 0.15), ("C-DOMAIN", 2, 0.15), ("C-OBSERVABILITY", 2, 0.15)]),
        "ROLE-SE2": ("3.0", [("C-JAVA", 4, 0.15), ("C-SPRING", 4, 0.15), ("C-KAFKA", 3, 0.15), ("C-AWS", 3, 0.15), ("C-TESTING", 4, 0.15), ("C-SECURITY", 3, 0.10), ("C-OBSERVABILITY", 3, 0.10), ("C-DOMAIN", 3, 0.05)]),
        "ROLE-SSA": ("2.0", [("C-ARCH", 4, 0.20), ("C-LEAD", 4, 0.15), ("C-COMM", 4, 0.15), ("C-MENTOR", 4, 0.15), ("C-FIN", 3, 0.10), ("C-DELIVERY", 4, 0.15), ("C-GOV", 4, 0.10)]),
        "ROLE-DE": ("2.0", [("C-AZURE", 3, 0.15), ("C-ADF", 3, 0.20), ("C-DBRICKS", 3, 0.20), ("C-SYNAPSE", 3, 0.20), ("C-PBI", 2, 0.10), ("C-POC", 3, 0.15)]),
    }
    result: list[CompetencyRequirement] = []
    for role_id, (version, rows) in specs.items():
        for competency_id, level, weight in rows:
            result.append(
                CompetencyRequirement(
                    role_id=role_id,
                    competency_id=competency_id,
                    required_level=level,
                    weight=weight,
                    version=version,
                    effective_from=date(2026, 1, 1),
                )
            )
    return result


def _employees() -> list[Employee]:
    consent = {"analytics": True, "learning": True, "vector_index": True, "retention_ack": True}
    rows = [
        Employee(
            employee_id="EMP-1001",
            full_name="Aarav Sharma",
            work_email="aarav.sharma@example.com",
            phone="+91 9876543210",
            date_of_birth=date(1997, 3, 14),
            gender="male",
            location="Pune",
            timezone="Asia/Kolkata",
            department="Engineering",
            job_family="Software Engineering",
            job_level="L2",
            current_role_id="ROLE-SE1",
            manager_id="EMP-2001",
            employment_type="full_time",
            joining_date=date(2026, 10, 19),
            status="onboarding",
            shift_pattern_id="SHIFT-GEN",
            consent_flags=consent,
            source_record_id="SYN-EMP-1001",
        ),
        Employee(
            employee_id="EMP-2045",
            full_name="Meera Iyer",
            work_email="meera.iyer@example.com",
            phone="+91 9876543211",
            date_of_birth=date(1992, 7, 21),
            gender="female",
            location="Bengaluru",
            timezone="Asia/Kolkata",
            department="Engineering",
            job_family="Software Engineering",
            job_level="L3",
            current_role_id="ROLE-SE2",
            manager_id="EMP-2001",
            employment_type="full_time",
            joining_date=date(2022, 6, 1),
            status="active",
            shift_pattern_id="SHIFT-GEN",
            consent_flags=consent,
            source_record_id="SYN-EMP-2045",
        ),
        Employee(
            employee_id="EMP-3077",
            full_name="Rohan Verma",
            work_email="rohan.verma@example.com",
            phone="+91 9876543212",
            date_of_birth=date(1994, 11, 2),
            gender="male",
            location="Hyderabad",
            timezone="Asia/Kolkata",
            department="Data",
            job_family="Data Engineering",
            job_level="L3",
            current_role_id="ROLE-DE",
            manager_id="EMP-3001",
            employment_type="full_time",
            joining_date=date(2023, 1, 9),
            status="active",
            shift_pattern_id="SHIFT-GEN",
            consent_flags=consent,
            source_record_id="SYN-EMP-3077",
        ),
        Employee(
            employee_id="EMP-4099",
            full_name="Ananya Rao",
            work_email="ananya.rao@example.com",
            phone="+91 9876543213",
            date_of_birth=date(1999, 1, 12),
            gender="female",
            location="Chennai",
            timezone="Asia/Kolkata",
            department="Engineering",
            job_family="Software Engineering",
            job_level="L2",
            current_role_id="ROLE-SE1",
            manager_id="EMP-2001",
            employment_type="full_time",
            joining_date=date(2026, 10, 26),
            status="onboarding",
            shift_pattern_id="SHIFT-GEN",
            consent_flags=consent,
            source_record_id="SYN-EMP-4099",
        ),
        Employee(
            employee_id="EMP-2001",
            full_name="Priya Nair",
            work_email="priya.nair@example.com",
            phone="+91 9876543220",
            location="Pune",
            timezone="Asia/Kolkata",
            department="Engineering",
            job_family="Engineering Management",
            job_level="L4",
            current_role_id="ROLE-MGR",
            manager_id="EMP-9001",
            employment_type="full_time",
            joining_date=date(2019, 4, 15),
            status="active",
            shift_pattern_id="SHIFT-GEN",
            consent_flags=consent,
            source_record_id="SYN-EMP-2001",
        ),
        Employee(
            employee_id="EMP-3001",
            full_name="Vikram Desai",
            work_email="vikram.desai@example.com",
            phone="+91 9876543221",
            location="Hyderabad",
            timezone="Asia/Kolkata",
            department="Data",
            job_family="Data Engineering",
            job_level="L4",
            current_role_id="ROLE-MGR",
            manager_id="EMP-9001",
            employment_type="full_time",
            joining_date=date(2018, 9, 3),
            status="active",
            shift_pattern_id="SHIFT-GEN",
            consent_flags=consent,
            source_record_id="SYN-EMP-3001",
        ),
        Employee(
            employee_id="EMP-5001",
            full_name="Kabir Shah",
            work_email="kabir.shah@example.com",
            phone="+91 9876543222",
            location="Bengaluru",
            timezone="Asia/Kolkata",
            department="Engineering",
            job_family="Software Engineering",
            job_level="L5",
            current_role_id="ROLE-SSA",
            manager_id="EMP-2001",
            employment_type="full_time",
            joining_date=date(2016, 2, 8),
            status="active",
            shift_pattern_id="SHIFT-GEN",
            consent_flags=consent,
            source_record_id="SYN-EMP-5001",
        ),
        Employee(
            employee_id="EMP-6001",
            full_name="Neha Gupta",
            work_email="neha.gupta@example.com",
            phone="+91 9876543223",
            location="Gurugram",
            timezone="Asia/Kolkata",
            department="People",
            job_family="People",
            job_level="L4",
            current_role_id="ROLE-HR",
            manager_id="EMP-9001",
            employment_type="full_time",
            joining_date=date(2020, 8, 17),
            status="active",
            shift_pattern_id="SHIFT-GEN",
            consent_flags=consent,
            source_record_id="SYN-EMP-6001",
        ),
        Employee(
            employee_id="EMP-7001",
            full_name="Aditya Menon",
            work_email="aditya.menon@example.com",
            phone="+91 9876543224",
            location="Pune",
            timezone="Asia/Kolkata",
            department="People",
            job_family="People",
            job_level="L4",
            current_role_id="ROLE-LND",
            manager_id="EMP-9001",
            employment_type="full_time",
            joining_date=date(2021, 3, 1),
            status="active",
            shift_pattern_id="SHIFT-GEN",
            consent_flags=consent,
            source_record_id="SYN-EMP-7001",
        ),
        Employee(
            employee_id="EMP-8001",
            full_name="Sameer Kulkarni",
            work_email="sameer.kulkarni@example.com",
            phone="+91 9876543225",
            location="Mumbai",
            timezone="Asia/Kolkata",
            department="Risk",
            job_family="Risk",
            job_level="L4",
            current_role_id="ROLE-AUD",
            manager_id="EMP-9001",
            employment_type="full_time",
            joining_date=date(2017, 7, 10),
            status="active",
            shift_pattern_id="SHIFT-GEN",
            consent_flags=consent,
            source_record_id="SYN-EMP-8001",
        ),
        Employee(
            employee_id="EMP-9001",
            full_name="Ravi Krishnan",
            work_email="ravi.krishnan@example.com",
            phone="+91 9876543226",
            location="Bengaluru",
            timezone="Asia/Kolkata",
            department="Engineering",
            job_family="Engineering Management",
            job_level="L7",
            current_role_id="ROLE-VP",
            manager_id="BOARD",
            employment_type="full_time",
            joining_date=date(2012, 1, 16),
            status="active",
            shift_pattern_id="SHIFT-GEN",
            consent_flags=consent,
            source_record_id="SYN-EMP-9001",
        ),
    ]
    priority = {
        "EMP-9001": 0,
        "EMP-2001": 1,
        "EMP-3001": 2,
        "EMP-5001": 3,
        "EMP-6001": 4,
        "EMP-7001": 5,
        "EMP-8001": 6,
    }
    return sorted(rows, key=lambda employee: priority.get(employee.employee_id, 10))


def _employee_skills() -> list[EmployeeSkill]:
    skills = {
        "EMP-1001": {"C-JAVA": 2, "C-SPRING": 2, "C-TESTING": 1, "C-SECURITY": 1, "C-DOMAIN": 1, "C-OBSERVABILITY": 0, "C-KAFKA": 0, "C-AWS": 0},
        "EMP-2045": {"C-JAVA": 4, "C-SPRING": 4, "C-KAFKA": 2, "C-AWS": 2, "C-TESTING": 4, "C-SECURITY": 2, "C-OBSERVABILITY": 2, "C-DOMAIN": 3, "C-ARCH": 2, "C-LEAD": 2, "C-COMM": 3, "C-MENTOR": 2, "C-FIN": 1, "C-DELIVERY": 3, "C-GOV": 2},
        "EMP-3077": {"C-AZURE": 1, "C-ADF": 1, "C-DBRICKS": 1, "C-SYNAPSE": 0, "C-PBI": 1, "C-POC": 1},
        "EMP-4099": {"C-JAVA": 2, "C-SPRING": 1, "C-TESTING": 1, "C-SECURITY": 1, "C-DOMAIN": 1, "C-OBSERVABILITY": 0, "C-KAFKA": 0, "C-AWS": 0},
    }
    result: list[EmployeeSkill] = []
    for employee_id, levels in skills.items():
        for competency_id, level in levels.items():
            result.append(
                EmployeeSkill(
                    employee_id=employee_id,
                    competency_id=competency_id,
                    current_level=level,
                    evidence_source="resume+appraisal+projects",
                    as_of=date(2026, 10, 31),
                    confidence=0.85,
                )
            )
    return result


def _job_descriptions() -> list[JobDescription]:
    jds = [
        JobDescription(
            jd_id="JD-SE1-v2",
            role_id="ROLE-SE1",
            title="Software Engineer I - Payments",
            version="2.0",
            effective_from=date(2026, 1, 1),
            status="active",
            owner="EMP-2001",
            document_uri="synthetic://jd/JD-SE1-v2",
            text="Software Engineer I in Payments. Build Spring Boot services, write tests, follow secure-coding standards, instrument services and learn the payments domain.",
            competencies=[{"competency_id": "C-JAVA", "required_level": 3, "weight": 0.20}, {"competency_id": "C-SPRING", "required_level": 3, "weight": 0.20}, {"competency_id": "C-TESTING", "required_level": 3, "weight": 0.15}, {"competency_id": "C-SECURITY", "required_level": 2, "weight": 0.15}, {"competency_id": "C-DOMAIN", "required_level": 2, "weight": 0.15}, {"competency_id": "C-OBSERVABILITY", "required_level": 2, "weight": 0.15}],
        ),
        JobDescription(
            jd_id="JD-SE2-v3",
            role_id="ROLE-SE2",
            title="Software Engineer II - Payments",
            version="3.0",
            effective_from=date(2026, 1, 1),
            status="active",
            owner="EMP-2001",
            document_uri="synthetic://jd/JD-SE2-v3",
            text="Software Engineer II owning services end to end: Java, Spring Boot, Kafka, AWS, testing, security, observability and payments domain depth.",
            competencies=[{"competency_id": "C-JAVA", "required_level": 4, "weight": 0.15}, {"competency_id": "C-SPRING", "required_level": 4, "weight": 0.15}, {"competency_id": "C-KAFKA", "required_level": 3, "weight": 0.15}, {"competency_id": "C-AWS", "required_level": 3, "weight": 0.15}, {"competency_id": "C-TESTING", "required_level": 4, "weight": 0.15}, {"competency_id": "C-SECURITY", "required_level": 3, "weight": 0.10}, {"competency_id": "C-OBSERVABILITY", "required_level": 3, "weight": 0.10}, {"competency_id": "C-DOMAIN", "required_level": 3, "weight": 0.05}],
        ),
        JobDescription(
            jd_id="JD-SSA-v2",
            role_id="ROLE-SSA",
            title="Senior Software Architect",
            version="2.0",
            effective_from=date(2026, 1, 1),
            status="active",
            owner="EMP-9001",
            document_uri="synthetic://jd/JD-SSA-v2",
            text="Senior architect leading architecture decisions, technical leadership, executive communication, mentoring, business cases, delivery planning and governance.",
            competencies=[{"competency_id": "C-ARCH", "required_level": 4, "weight": 0.20}, {"competency_id": "C-LEAD", "required_level": 4, "weight": 0.15}, {"competency_id": "C-COMM", "required_level": 4, "weight": 0.15}, {"competency_id": "C-MENTOR", "required_level": 4, "weight": 0.15}, {"competency_id": "C-FIN", "required_level": 3, "weight": 0.10}, {"competency_id": "C-DELIVERY", "required_level": 4, "weight": 0.15}, {"competency_id": "C-GOV", "required_level": 4, "weight": 0.10}],
        ),
        JobDescription(
            jd_id="JD-DE-v2",
            role_id="ROLE-DE",
            title="Data Engineer - Customer 360",
            version="2.0",
            effective_from=date(2026, 1, 1),
            status="active",
            owner="EMP-3001",
            document_uri="synthetic://jd/JD-DE-v2",
            text="Data engineer for Customer 360: Azure landing zone, ADF ingestion, Databricks transformations, Synapse serving, Power BI and PoC delivery.",
            competencies=[{"competency_id": "C-AZURE", "required_level": 3, "weight": 0.15}, {"competency_id": "C-ADF", "required_level": 3, "weight": 0.20}, {"competency_id": "C-DBRICKS", "required_level": 3, "weight": 0.20}, {"competency_id": "C-SYNAPSE", "required_level": 3, "weight": 0.20}, {"competency_id": "C-PBI", "required_level": 2, "weight": 0.10}, {"competency_id": "C-POC", "required_level": 3, "weight": 0.15}],
        ),
        JobDescription(
            jd_id="JD-SE1-v1",
            role_id="ROLE-SE1",
            title="Software Engineer I - Payments (retired)",
            version="1.0",
            effective_from=date(2024, 1, 1),
            effective_to=date(2025, 12, 31),
            status="retired",
            owner="EMP-2001",
            document_uri="synthetic://jd/JD-SE1-v1",
            text="Retired version of the Software Engineer I job description. Kept for audit only.",
            competencies=[{"competency_id": "C-JAVA", "required_level": 2, "weight": 0.5}, {"competency_id": "C-SPRING", "required_level": 2, "weight": 0.5}],
        ),
    ]
    for jd in jds:
        jd.checksum = sha256_text(jd.text)
    return jds


def _resumes() -> list[Resume]:
    rows = [
        Resume(
            resume_id="RES-1001",
            employee_id="EMP-1001",
            document_id="DOC-RES-1001",
            source_file="aarav_sharma_resume.txt",
            parsed_text="Aarav Sharma, aarav.sharma@example.com, +91 9876543210. Two years of Java and Spring Boot. Built REST services and unit tests. Exposure to AWS through a hackathon.",
            parsed_json={"skills": ["Java", "Spring Boot", "REST", "JUnit", "AWS basics"], "skill_levels": {"C-JAVA": 2, "C-SPRING": 2, "C-TESTING": 1, "C-AWS": 1}},
            years_experience=2.0,
            extraction_confidence=0.86,
            submitted_at=_dt("2026-10-10T09:00:00"),
        ),
        Resume(
            resume_id="RES-2045",
            employee_id="EMP-2045",
            document_id="DOC-RES-2045",
            source_file="meera_iyer_resume.txt",
            parsed_text="Meera Iyer, meera.iyer@example.com. Six years building payments services with Java, Spring Boot, Kafka and AWS. Led a three-engineer workstream and mentored two interns.",
            parsed_json={"skills": ["Java", "Spring Boot", "Kafka", "AWS", "Testing", "Mentoring"], "skill_levels": {"C-JAVA": 4, "C-SPRING": 4, "C-KAFKA": 2, "C-AWS": 2, "C-TESTING": 4}},
            years_experience=6.0,
            extraction_confidence=0.91,
            submitted_at=_dt("2022-05-10T09:00:00"),
        ),
        Resume(
            resume_id="RES-3077",
            employee_id="EMP-3077",
            document_id="DOC-RES-3077",
            source_file="rohan_verma_resume.txt",
            parsed_text="Rohan Verma, rohan.verma@example.com. Four years of data engineering with Azure Data Factory, Databricks and SQL. Built batch ingestion pipelines and Power BI reports.",
            parsed_json={"skills": ["Azure", "ADF", "Databricks", "SQL", "Power BI"], "skill_levels": {"C-AZURE": 1, "C-ADF": 1, "C-DBRICKS": 1, "C-PBI": 1}},
            years_experience=4.0,
            extraction_confidence=0.88,
            submitted_at=_dt("2023-01-01T09:00:00"),
        ),
        Resume(
            resume_id="RES-4099",
            employee_id="EMP-4099",
            document_id="DOC-RES-4099",
            source_file="ananya_rao_resume.txt",
            parsed_text="Ananya Rao, ananya.rao@example.com. One year of Java and Spring Boot. Familiar with testing and Git.",
            parsed_json={"skills": ["Java", "Spring Boot", "Git"], "skill_levels": {"C-JAVA": 2, "C-SPRING": 1, "C-TESTING": 1}},
            years_experience=1.0,
            extraction_confidence=0.72,
            submitted_at=_dt("2026-10-18T09:00:00"),
        ),
    ]
    for resume in rows:
        resume.checksum = sha256_text(resume.parsed_text)
    return rows


def _interviews() -> list[InterviewFeedback]:
    return [
        InterviewFeedback(
            feedback_id="INT-1001-R1",
            employee_id="EMP-1001",
            interview_id="INT-1001",
            round="technical-1",
            interviewer_role="SME",
            overall_recommendation="hire",
            strengths=["Java fundamentals", "clear communication"],
            improvement_areas=["distributed systems", "testing depth"],
            ratings={"communication": 3.0, "coding": 3.0, "system_design": 2.0},
            comments="Solid fundamentals. Needs structured testing practice and Kafka exposure.",
            submitted_at=_dt("2026-10-16T14:00:00"),
        ),
        InterviewFeedback(
            feedback_id="INT-1001-R2",
            employee_id="EMP-1001",
            interview_id="INT-1001",
            round="technical-2",
            interviewer_role="manager",
            overall_recommendation="hire",
            strengths=["ownership", "learning speed"],
            improvement_areas=["observability", "AWS"],
            ratings={"communication": 3.0, "coding": 3.0, "system_design": 2.0},
            comments="Good ownership signal. Pair on CloudWatch and release checklists in week one.",
            submitted_at=_dt("2026-10-17T11:00:00"),
        ),
        InterviewFeedback(
            feedback_id="INT-2045-R1",
            employee_id="EMP-2045",
            interview_id="INT-2045",
            round="promotion-panel",
            interviewer_role="SME",
            overall_recommendation="ready_next_cycle",
            strengths=["delivery", "communication"],
            improvement_areas=["architecture governance", "finance"],
            ratings={"architecture": 3.0, "leadership": 3.0, "communication": 4.0},
            comments="Ready for stretch architecture scope with governance mentoring.",
            submitted_at=_dt("2026-08-20T10:00:00"),
        ),
    ]


def _week1_notes() -> list[Week1Note]:
    return [
        Week1Note(
            note_id="W1-1001-1",
            employee_id="EMP-1001",
            author_role="manager",
            observed_date=date(2026, 10, 21),
            category="responsibility",
            note_text="Owns API changes for the payments service. Needs support on Kafka consumer setup and the release checklist.",
            linked_jd_id="JD-SE1-v2",
            reconciliation_status="confirmed",
            confidence=0.85,
        ),
        Week1Note(
            note_id="W1-1001-2",
            employee_id="EMP-1001",
            author_role="buddy",
            observed_date=date(2026, 10, 22),
            category="tooling",
            note_text="AWS account access pending. Can pair on CloudWatch dashboards once access is granted.",
            linked_jd_id="JD-SE1-v2",
            reconciliation_status="confirmed",
            confidence=0.78,
        ),
        Week1Note(
            note_id="W1-3077-1",
            employee_id="EMP-3077",
            author_role="manager",
            observed_date=date(2026, 10, 30),
            category="scope",
            note_text="PoC requires ADF ingestion and Databricks transformation. Synapse serving is the main new area.",
            linked_jd_id="JD-DE-v2",
            reconciliation_status="confirmed",
            confidence=0.88,
        ),
        Week1Note(
            note_id="W1-4099-1",
            employee_id="EMP-4099",
            author_role="manager",
            observed_date=date(2026, 10, 28),
            category="scope_conflict",
            note_text="JD says Kafka is required, but the week-one note says Kafka is not required for the first release.",
            linked_jd_id="JD-SE1-v2",
            reconciliation_status="conflicts",
            confidence=0.60,
        ),
    ]


def _appraisals() -> list[Appraisal]:
    return [
        Appraisal(
            appraisal_id="APR-2045-2025H2",
            employee_id="EMP-2045",
            cycle="2025-H2",
            reviewer_id="EMP-2001",
            ratings={"architecture": 3.5, "leadership": 3.0, "communication": 4.0, "mentoring": 3.0, "finance": 2.0, "delivery": 4.0, "governance": 3.0},
            summary="Strong delivery and communication. Ready for architecture scope with mentoring support.",
            promotion_recommendation="promote_next_cycle",
            effective_date=date(2026, 1, 1),
        ),
        Appraisal(
            appraisal_id="APR-3077-2026H1",
            employee_id="EMP-3077",
            cycle="2026-H1",
            reviewer_id="EMP-3001",
            ratings={"azure": 3.0, "adf": 3.0, "databricks": 2.5, "synapse": 2.0, "powerbi": 3.0, "poc": 3.0},
            summary="Reliable data engineer. Needs deeper Synapse and end-to-end PoC ownership.",
            promotion_recommendation="not_now",
            effective_date=date(2026, 4, 1),
        ),
    ]


def _feedback_360() -> list[Feedback360]:
    return [
        Feedback360(
            feedback_id="FB-2045-PEER",
            employee_id="EMP-2045",
            reviewer_type="peer",
            relationship="same team",
            ratings={"collaboration": 4.0, "communication": 4.0, "mentoring": 3.0},
            strengths=["unblocks others", "clear written updates"],
            development_areas=["delegate more", "finance fluency"],
            comments="Meera makes complex delivery status easy to understand.",
            submitted_at=_dt("2026-09-15T09:00:00"),
        ),
        Feedback360(
            feedback_id="FB-2045-SKIP",
            employee_id="EMP-2045",
            reviewer_type="skip_level",
            relationship="two levels up",
            ratings={"leadership": 3.0, "communication": 4.0, "delivery": 4.0},
            strengths=["customer focus", "follow-through"],
            development_areas=["architecture governance", "executive storytelling"],
            comments="Ready for a scoped architecture role with a mentor.",
            submitted_at=_dt("2026-09-20T09:00:00"),
        ),
        Feedback360(
            feedback_id="FB-3077-PEER",
            employee_id="EMP-3077",
            reviewer_type="peer",
            relationship="same team",
            ratings={"collaboration": 4.0, "data_quality": 3.0, "delivery": 3.0},
            strengths=["reliable pipelines", "documentation"],
            development_areas=["serving layer design", "demo storytelling"],
            comments="Rohan is dependable and documents runbooks well.",
            submitted_at=_dt("2026-09-12T09:00:00"),
        ),
    ]


def _projects() -> list[ProjectHistory]:
    return [
        ProjectHistory(
            project_id="PRJ-2045-1",
            employee_id="EMP-2045",
            project_name="Payments Platform Modernization",
            role="tech lead",
            start_date=date(2024, 1, 1),
            end_date=date(2026, 6, 30),
            tech_stack=["Java", "Spring Boot", "Kafka", "AWS"],
            delivery_outcome="delivered",
            complexity="high",
            evidence_uri="synthetic://projects/PRJ-2045-1",
        ),
        ProjectHistory(
            project_id="PRJ-2045-2",
            employee_id="EMP-2045",
            project_name="Merchant Onboarding",
            role="senior engineer",
            start_date=date(2022, 8, 1),
            end_date=date(2023, 12, 31),
            tech_stack=["Java", "Spring Boot", "Testing"],
            delivery_outcome="delivered",
            complexity="medium",
            evidence_uri="synthetic://projects/PRJ-2045-2",
        ),
        ProjectHistory(
            project_id="PRJ-3077-1",
            employee_id="EMP-3077",
            project_name="Customer 360 Ingestion",
            role="data engineer",
            start_date=date(2024, 3, 1),
            end_date=date(2025, 12, 31),
            tech_stack=["Azure", "ADF", "Databricks", "SQL"],
            delivery_outcome="delivered",
            complexity="medium",
            evidence_uri="synthetic://projects/PRJ-3077-1",
        ),
        ProjectHistory(
            project_id="PRJ-1001-1",
            employee_id="EMP-1001",
            project_name="Campus Payments Lab",
            role="developer",
            start_date=date(2025, 1, 1),
            end_date=date(2025, 5, 31),
            tech_stack=["Java", "Spring Boot", "JUnit"],
            delivery_outcome="delivered",
            complexity="low",
            evidence_uri="synthetic://projects/PRJ-1001-1",
        ),
    ]


def _assignments() -> list[Assignment]:
    return [
        Assignment(
            assignment_id="ASG-1001",
            employee_id="EMP-1001",
            type="onboarding",
            title="Onboarding: Payments API",
            brief_text="Build and ship a small payments API change. Complete the security and observability checklist, then present a brown-bag on the payments domain.",
            current_stack=["Java", "Spring Boot"],
            target_stack=["Java", "Spring Boot", "Kafka", "AWS", "Testing", "Security", "Observability", "Payments Domain"],
            start_date=date(2026, 11, 9),
            end_date=date(2027, 2, 1),
            manager_id="EMP-2001",
            urgency="high",
            target_jd_id="JD-SE1-v2",
            status="active",
        ),
        Assignment(
            assignment_id="ASG-2045",
            employee_id="EMP-2045",
            type="promotion",
            title="Technical Lead Readiness - Payments",
            brief_text="Lead an architecture review for payments modernization, mentor two engineers, own a delivery plan and run a governance checklist.",
            current_stack=["Java", "Spring Boot", "Kafka", "AWS", "Testing", "Security", "Observability", "Payments Domain"],
            target_stack=["Solution Architecture", "Technical Leadership", "Executive Communication", "Mentoring", "Engineering Finance", "Delivery Planning", "Architecture Governance"],
            start_date=date(2026, 11, 16),
            end_date=date(2027, 5, 31),
            manager_id="EMP-2001",
            urgency="normal",
            target_jd_id="JD-SSA-v2",
            status="active",
        ),
        Assignment(
            assignment_id="ASG-3077",
            employee_id="EMP-3077",
            type="poc",
            title="Customer 360 PoC",
            brief_text="Deliver an eight-week Customer 360 PoC using Azure Data Factory, Databricks and Synapse. Demo on 2026-12-28 and include a Power BI dashboard and runbook.",
            current_stack=["Azure", "ADF", "Databricks"],
            target_stack=["Azure", "ADF", "Databricks", "Synapse", "Power BI", "PoC Delivery"],
            start_date=date(2026, 11, 2),
            end_date=date(2026, 12, 28),
            manager_id="EMP-3001",
            urgency="high",
            target_jd_id="JD-DE-v2",
            status="active",
        ),
        Assignment(
            assignment_id="ASG-4099",
            employee_id="EMP-4099",
            type="onboarding",
            title="Onboarding: Payments API (case 4)",
            brief_text="Build a payments API change and complete the onboarding checklist. Contact the buddy for access.",
            current_stack=["Java"],
            target_stack=["Java", "Spring Boot", "Testing", "Security"],
            start_date=date(2026, 11, 9),
            end_date=date(2027, 2, 1),
            manager_id="EMP-2001",
            urgency="normal",
            target_jd_id="JD-SE1-v2",
            status="active",
        ),
    ]


def _milestones() -> list[AssignmentMilestone]:
    return [
        AssignmentMilestone(milestone_id="MS-1001-1", assignment_id="ASG-1001", name="Security checklist", due_datetime=_dt("2026-11-20T17:00:00"), type="checkpoint"),
        AssignmentMilestone(milestone_id="MS-1001-2", assignment_id="ASG-1001", name="API demo", due_datetime=_dt("2026-12-18T17:00:00"), type="checkpoint"),
        AssignmentMilestone(milestone_id="MS-2045-1", assignment_id="ASG-2045", name="Architecture review", due_datetime=_dt("2026-12-11T17:00:00"), type="checkpoint"),
        AssignmentMilestone(milestone_id="MS-2045-2", assignment_id="ASG-2045", name="Mentoring evidence", due_datetime=_dt("2027-01-15T17:00:00"), type="checkpoint"),
        AssignmentMilestone(milestone_id="MS-2045-3", assignment_id="ASG-2045", name="Delivery plan", due_datetime=_dt("2027-02-12T17:00:00"), type="checkpoint"),
        AssignmentMilestone(milestone_id="MS-3077-1", assignment_id="ASG-3077", name="Ingestion pipeline", due_datetime=_dt("2026-11-20T17:00:00"), type="checkpoint"),
        AssignmentMilestone(milestone_id="MS-3077-2", assignment_id="ASG-3077", name="Databricks transformation", due_datetime=_dt("2026-12-04T17:00:00"), type="checkpoint"),
        AssignmentMilestone(milestone_id="MS-3077-3", assignment_id="ASG-3077", name="PoC demo", due_datetime=_dt("2026-12-28T17:00:00"), type="hard_deadline", hard_deadline=True),
    ]


def _modules() -> list[LearningModule]:
    specs = [
        ("MOD-ONB-JAVA", "Java 17 for Service Engineering", 10.0, ["C-JAVA"], "onboarding", "2026-01-01"),
        ("MOD-ONB-SPRING", "Spring Boot Service Patterns", 10.0, ["C-SPRING"], "onboarding", "2026-01-01"),
        ("MOD-ONB-KAFKA", "Kafka Consumer Reliability", 10.0, ["C-KAFKA"], "onboarding", "2026-01-01"),
        ("MOD-ONB-AWS", "AWS Core for Engineers", 12.0, ["C-AWS"], "onboarding", "2026-01-01"),
        ("MOD-ONB-TEST", "Testing Pyramid and Contract Tests", 8.0, ["C-TESTING"], "onboarding", "2026-01-01"),
        ("MOD-ONB-SEC", "Secure Coding and Secrets", 6.0, ["C-SECURITY"], "onboarding", "2026-01-01"),
        ("MOD-ONB-OBS", "Observability with Metrics and Traces", 10.0, ["C-OBSERVABILITY"], "onboarding", "2026-01-01"),
        ("MOD-ONB-DOMAIN", "Payments Domain Primer", 4.0, ["C-DOMAIN"], "onboarding", "2026-01-01"),
        ("MOD-PRM-ARCH", "Solution Architecture Studio", 12.0, ["C-ARCH"], "promotion", "2026-01-01"),
        ("MOD-PRM-LEAD", "Technical Leadership Lab", 8.0, ["C-LEAD"], "promotion", "2026-01-01"),
        ("MOD-PRM-COMM", "Executive Communication", 6.0, ["C-COMM"], "promotion", "2026-01-01"),
        ("MOD-PRM-MENTOR", "Mentoring and Feedback", 6.0, ["C-MENTOR"], "promotion", "2026-01-01"),
        ("MOD-PRM-FIN", "Engineering Finance and Business Case", 8.0, ["C-FIN"], "promotion", "2026-01-01"),
        ("MOD-PRM-DELIVERY", "Delivery Planning and Risk", 10.0, ["C-DELIVERY"], "promotion", "2026-01-01"),
        ("MOD-PRM-GOV", "Architecture Governance", 12.0, ["C-GOV"], "promotion", "2026-01-01"),
        ("MOD-POC-AZURE", "Azure Fundamentals for Data", 6.0, ["C-AZURE"], "poc", "2026-01-01"),
        ("MOD-POC-ADF", "Azure Data Factory Pipelines", 10.0, ["C-ADF"], "poc", "2026-01-01"),
        ("MOD-POC-DBRICKS", "Databricks Lakehouse", 8.0, ["C-DBRICKS"], "poc", "2026-01-01"),
        ("MOD-POC-SYNAPSE", "Synapse Serving and Security", 8.0, ["C-SYNAPSE"], "poc", "2026-01-01"),
        ("MOD-POC-PBI", "Power BI Executive Dashboard", 8.0, ["C-PBI"], "poc", "2026-01-01"),
        ("MOD-POC-DELIVERY", "PoC Delivery and Demo", 8.0, ["C-POC"], "poc", "2026-01-01"),
    ]
    return [
        LearningModule(
            module_id=module_id,
            title=title,
            description=f"{title} module for the {track} track.",
            provider="Internal Academy",
            duration_hours=duration,
            level="intermediate",
            competencies_covered=competencies,
            delivery_mode="blended",
            version="2.0",
            status="active",
            effective_from=date.fromisoformat(effective),
            track=track,
        )
        for module_id, title, duration, competencies, track, effective in specs
    ]


def _prerequisites() -> list[ModulePrerequisite]:
    edges = [
        ("MOD-ONB-SPRING", "MOD-ONB-JAVA"),
        ("MOD-ONB-KAFKA", "MOD-ONB-SPRING"),
        ("MOD-ONB-AWS", "MOD-ONB-SPRING"),
        ("MOD-ONB-TEST", "MOD-ONB-JAVA"),
        ("MOD-ONB-SEC", "MOD-ONB-SPRING"),
        ("MOD-ONB-OBS", "MOD-ONB-AWS"),
        ("MOD-PRM-LEAD", "MOD-PRM-ARCH"),
        ("MOD-PRM-MENTOR", "MOD-PRM-LEAD"),
        ("MOD-PRM-DELIVERY", "MOD-PRM-ARCH"),
        ("MOD-PRM-FIN", "MOD-PRM-DELIVERY"),
        ("MOD-PRM-GOV", "MOD-PRM-ARCH"),
        ("MOD-POC-ADF", "MOD-POC-AZURE"),
        ("MOD-POC-DBRICKS", "MOD-POC-ADF"),
        ("MOD-POC-SYNAPSE", "MOD-POC-DBRICKS"),
        ("MOD-POC-PBI", "MOD-POC-SYNAPSE"),
        ("MOD-POC-DELIVERY", "MOD-POC-SYNAPSE"),
    ]
    return [ModulePrerequisite(module_id=module_id, prerequisite_module_id=prereq) for module_id, prereq in edges]


TASK_TEXT = {
    "MOD-ONB-JAVA": "Refactor a payments service endpoint using Java 17 features; include tests and a short design note.",
    "MOD-ONB-SPRING": "Build a Spring Boot service with validation, error handling and integration tests.",
    "MOD-ONB-KAFKA": "Implement an idempotent Kafka consumer with retry/DLQ and a failure demo.",
    "MOD-ONB-AWS": "Deploy the service to AWS with least-privilege IAM and document cost/security trade-offs.",
    "MOD-ONB-TEST": "Create a test pyramid and contract tests for the payments API; show coverage and mutation results.",
    "MOD-ONB-SEC": "Threat-model the API and fix two secure-coding findings; attach evidence.",
    "MOD-ONB-OBS": "Instrument metrics, logs and traces; create a dashboard and alert runbook.",
    "MOD-ONB-DOMAIN": "Explain the payments domain and map three business rules to code and tests.",
    "MOD-PRM-ARCH": "Produce an ADR and architecture review for payments modernization; defend trade-offs.",
    "MOD-PRM-LEAD": "Lead a cross-team delivery review; show decisions, influence and follow-through.",
    "MOD-PRM-COMM": "Present a ten-minute executive brief with options, risks and a recommendation.",
    "MOD-PRM-MENTOR": "Mentor two engineers; provide feedback evidence and growth plans.",
    "MOD-PRM-FIN": "Build a business case with cost, benefit and sensitivity analysis.",
    "MOD-PRM-DELIVERY": "Create a delivery plan with dependencies, risks and contingency.",
    "MOD-PRM-GOV": "Run a governance checklist and produce an exception decision.",
    "MOD-POC-AZURE": "Provision a secure Azure resource group with IaC and cost tags.",
    "MOD-POC-ADF": "Build an incremental ingestion pipeline with parameterization and monitoring.",
    "MOD-POC-DBRICKS": "Implement bronze and silver transformations with data-quality checks.",
    "MOD-POC-SYNAPSE": "Expose a curated serving layer with row-level security and workload isolation.",
    "MOD-POC-PBI": "Build an executive dashboard with three KPIs and a data refresh runbook.",
    "MOD-POC-DELIVERY": "Deliver the PoC demo, runbook and decision memo; record the demo.",
}


def _rubric_spec(track: str) -> tuple[str, float, str, list[str], list[tuple[str, str, float]]]:
    if track == "promotion":
        return (
            "stretch_assignment",
            0.75,
            "manager",
            ["ADR", "architecture review recording", "stakeholder feedback", "delivery plan"],
            [
                ("architecture_judgement", "Architecture judgement", 0.30),
                ("leadership_influence", "Leadership and influence", 0.25),
                ("business_finance", "Business and finance", 0.20),
                ("governance_risk", "Governance and risk", 0.25),
            ],
        )
    if track == "poc":
        return (
            "poc_deliverable",
            0.75,
            "SME",
            ["pipeline artifact", "data-quality report", "demo recording", "runbook"],
            [
                ("pipeline_correctness", "Pipeline correctness", 0.30),
                ("data_quality", "Data quality", 0.20),
                ("serving_security", "Serving and security", 0.25),
                ("demo_runbook", "Demo and runbook", 0.25),
            ],
        )
    return (
        "practical_task",
        0.70,
        "SME",
        ["repository link", "test report", "demo recording", "design note"],
        [
            ("functional_correctness", "Functional correctness", 0.35),
            ("testing_quality", "Testing and quality", 0.25),
            ("security_observability", "Security and observability", 0.20),
            ("communication_demo", "Communication and demo", 0.20),
        ],
    )


def _rubrics(modules: list[LearningModule]) -> list[RubricTemplate]:
    rubrics: list[RubricTemplate] = []
    for module in modules:
        task_type, threshold, reviewer, evidence, criteria = _rubric_spec(module.track)
        rubric_id = f"RUB-{module.module_id}-v2"
        rubrics.append(
            RubricTemplate(
                rubric_id=rubric_id,
                module_id=module.module_id,
                version="2.0",
                task_type=task_type,
                task_description=TASK_TEXT.get(module.module_id, f"Complete the practical task for {module.title}."),
                pass_threshold=threshold,
                reviewer_role=reviewer,
                evidence_required=evidence,
                criteria=[
                    RubricCriterion(
                        criterion_id=criterion_id,
                        name=name,
                        weight=weight,
                        level_descriptors={
                            "1": "Not demonstrated",
                            "2": "Partially demonstrated",
                            "3": "Meets threshold",
                            "4": "Exceeds threshold",
                            "5": "Reference quality",
                        },
                    )
                    for criterion_id, name, weight in criteria
                ],
                effective_from=date(2026, 1, 1),
                status="active",
            )
        )
    rubrics.append(
        RubricTemplate(
            rubric_id="RUB-MOD-ONB-JAVA-v1",
            module_id="MOD-ONB-JAVA",
            version="1.0",
            task_type="practical_task",
            task_description="Retired Java assessment used before the 2026 catalogue refresh.",
            pass_threshold=0.70,
            reviewer_role="SME",
            evidence_required=["repository link", "test report"],
            criteria=[
                RubricCriterion(criterion_id="functional_correctness", name="Functional correctness", weight=0.5),
                RubricCriterion(criterion_id="testing_quality", name="Testing and quality", weight=0.5),
            ],
            effective_from=date(2024, 1, 1),
            status="retired",
        )
    )
    return rubrics


def _signals() -> list[ScheduleSignal]:
    rows = [
        ("SIG-1001-LEAVE", "EMP-1001", "leave", "2026-11-16T00:00:00", "2026-11-20T23:59:59", None, 0.0, "HRIS"),
        ("SIG-1001-SHIFT", "EMP-1001", "shift", "2026-10-01T00:00:00", "2027-12-31T23:59:59", 6.0, 1.0, "HRIS"),
        ("SIG-1001-LOAD", "EMP-1001", "high_load", "2026-12-07T00:00:00", "2026-12-18T23:59:59", None, 0.5, "delivery_planning"),
        ("SIG-2045-SHIFT", "EMP-2045", "shift", "2026-10-01T00:00:00", "2027-12-31T23:59:59", 6.0, 1.0, "HRIS"),
        ("SIG-2045-LEAVE", "EMP-2045", "leave", "2026-12-21T00:00:00", "2026-12-31T23:59:59", None, 0.0, "HRIS"),
        ("SIG-2045-LOAD", "EMP-2045", "high_load", "2027-01-05T00:00:00", "2027-01-16T23:59:59", None, 0.5, "delivery_planning"),
        ("SIG-3077-SHIFT", "EMP-3077", "shift", "2026-10-01T00:00:00", "2027-12-31T23:59:59", 6.0, 1.0, "HRIS"),
        ("SIG-3077-LEAVE", "EMP-3077", "leave", "2026-11-23T00:00:00", "2026-11-27T23:59:59", None, 0.0, "HRIS"),
        ("SIG-3077-LOAD", "EMP-3077", "high_load", "2026-11-30T00:00:00", "2026-12-11T23:59:59", None, 0.5, "delivery_planning"),
    ]
    return [
        ScheduleSignal(
            signal_id=signal_id,
            employee_id=employee_id,
            signal_type=signal_type,
            start_datetime=_dt(start),
            end_datetime=_dt(end),
            weekly_hours_override=hours,
            impact_factor=impact,
            source_system=source,
            approved=True,
            version="1.0",
        )
        for signal_id, employee_id, signal_type, start, end, hours, impact, source in rows
    ]


def _documents(jds: list[JobDescription], resumes: list[Resume], modules: list[LearningModule], rubrics: list[RubricTemplate], assignments: list[Assignment], week1: list[Week1Note]) -> list[Document]:
    documents: list[Document] = []
    for jd in jds:
        documents.append(
            Document(
                doc_id=f"DOC-{jd.jd_id}",
                doc_type="job_description",
                title=jd.title,
                text=jd.text,
                version=jd.version,
                effective_date=jd.effective_from,
                access_class="internal",
            )
        )
    for resume in resumes:
        documents.append(
            Document(
                doc_id=resume.document_id,
                doc_type="resume",
                employee_id=resume.employee_id,
                title=f"Resume - {resume.employee_id}",
                text=resume.parsed_text,
                version="1.0",
                effective_date=resume.submitted_at.date() if resume.submitted_at else None,
                access_class="restricted",
            )
        )
    rubric_by_module = {rubric.module_id: rubric for rubric in rubrics if rubric.status == "active"}
    for module in modules:
        rubric = rubric_by_module.get(module.module_id)
        if not rubric:
            continue
        criteria_text = "; ".join(
            f"{criterion.name} ({int(criterion.weight * 100)}%)" for criterion in rubric.criteria
        )
        documents.append(
            Document(
                doc_id=f"DOC-{rubric.rubric_id}",
                doc_type="rubric",
                title=f"Rubric - {module.title}",
                text=f"{rubric.task_description} Criteria: {criteria_text}. Pass threshold: {rubric.pass_threshold}.",
                version=rubric.version,
                effective_date=rubric.effective_from,
                access_class="internal",
            )
        )
    for assignment in assignments:
        documents.append(
            Document(
                doc_id=f"DOC-{assignment.assignment_id}",
                doc_type="assignment_brief",
                employee_id=assignment.employee_id,
                title=assignment.title,
                text=assignment.brief_text,
                version="1.0",
                effective_date=assignment.start_date,
                access_class="team",
            )
        )
    for note in week1:
        documents.append(
            Document(
                doc_id=f"DOC-{note.note_id}",
                doc_type="week1_note",
                employee_id=note.employee_id,
                title=f"Week 1 note - {note.note_id}",
                text=note.note_text,
                version="1.0",
                effective_date=note.observed_date,
                access_class="team",
            )
        )
    documents.extend(
        [
            Document(
                doc_id="DOC-3077-KT",
                doc_type="kt_document",
                employee_id="EMP-3077",
                title="Customer 360 KT notes",
                text="The PoC ingests CRM and billing extracts with ADF, lands bronze Delta tables, transforms in Databricks, serves curated tables in Synapse and publishes Power BI KPIs. The demo must show row-level security and a refresh runbook.",
                version="1.0",
                effective_date=date(2026, 10, 28),
                access_class="internal",
            ),
            Document(
                doc_id="DOC-3077-MEET",
                doc_type="meeting_notes",
                employee_id="EMP-3077",
                title="Customer 360 PoC kick-off",
                text="Stakeholders agreed the demo date is fixed at 2026-12-28. Scope includes ingestion, Databricks transformation, Synapse serving and one executive dashboard. Out of scope: real-time streaming and production cutover.",
                version="1.0",
                effective_date=date(2026, 10, 30),
                access_class="internal",
            ),
            Document(
                doc_id="DOC-3077-TRANSCRIPT",
                doc_type="meeting_transcript",
                employee_id="EMP-3077",
                title="Customer 360 stakeholder transcript",
                text="Manager: The hard demo date is 2026-12-28. SME: Focus on a reliable batch pipeline and a clear runbook. Data engineer: Synapse security is the main unknown.",
                version="1.0",
                effective_date=date(2026, 10, 30),
                access_class="restricted",
            ),
            Document(
                doc_id="DOC-1001-POLICY",
                doc_type="onboarding_policy",
                title="Engineering onboarding policy",
                text="New engineers complete role-based practical tasks, security training and an observability checklist within the first twelve weeks. Managers review evidence and approve the learning plan.",
                version="1.0",
                effective_date=date(2026, 1, 1),
                access_class="internal",
            ),
            Document(
                doc_id="DOC-4099-LEAK",
                doc_type="onboarding_note",
                employee_id="EMP-4099",
                title="Unredacted onboarding note",
                text="Call Ananya Rao on +91 9876543213 or ananya.rao@example.com. Aadhaar 1234-5678-9012 must not be stored in free text.",
                version="1.0",
                effective_date=date(2026, 10, 28),
                access_class="restricted",
            ),
        ]
    )
    for document in documents:
        document.checksum = sha256_text(document.text)
    return documents


def build_batch() -> IngestionBatch:
    roles = _roles()
    competencies = _competencies()
    requirements = _requirements()
    employees = _employees()
    skills = _employee_skills()
    jds = _job_descriptions()
    resumes = _resumes()
    interviews = _interviews()
    week1 = _week1_notes()
    appraisals = _appraisals()
    feedback = _feedback_360()
    projects = _projects()
    assignments = _assignments()
    milestones = _milestones()
    modules = _modules()
    prerequisites = _prerequisites()
    rubrics = _rubrics(modules)
    signals = _signals()
    documents = _documents(jds, resumes, modules, rubrics, assignments, week1)
    return IngestionBatch(
        employees=employees,
        roles=roles,
        competencies=competencies,
        competency_requirements=requirements,
        employee_skills=skills,
        job_descriptions=jds,
        resumes=resumes,
        interview_feedback=interviews,
        week1_notes=week1,
        appraisals=appraisals,
        feedback_360=feedback,
        project_history=projects,
        assignments=assignments,
        assignment_milestones=milestones,
        learning_modules=modules,
        module_prerequisites=prerequisites,
        rubric_templates=rubrics,
        schedule_signals=signals,
        documents=documents,
    )


def build_malformed_records() -> list[tuple[str, dict]]:
    """Variants M1-M10 from docs/11. M5 is a missing feed, exercised at feature/plan time."""

    valid_employee = {
        "employee_id": "EMP-4099",
        "full_name": "Ananya Rao",
        "work_email": "ananya.rao@example.com",
        "department": "Engineering",
        "job_family": "Software Engineering",
        "job_level": "L2",
        "current_role_id": "ROLE-SE1",
        "manager_id": "EMP-2001",
        "employment_type": "full_time",
        "joining_date": "2026-10-26",
        "status": "onboarding",
    }
    return [
        ("employee", {**valid_employee, "employee_id": "EMP-4098", "full_name": "Missing Role", "current_role_id": None}),
        (
            "assignment",
            {
                "assignment_id": "ASG-4099-PII",
                "employee_id": "EMP-4099",
                "type": "onboarding",
                "title": "PII leak in brief",
                "brief_text": "Call +91 9876543213 or email ananya.rao@example.com. Aadhaar 1234-5678-9012 was pasted into the brief.",
                "current_stack": ["Java"],
                "target_stack": ["Java", "Spring Boot"],
                "start_date": "2026-11-09",
                "end_date": "2027-02-01",
                "manager_id": "EMP-2001",
                "urgency": "normal",
                "target_jd_id": "JD-SE1-v2",
                "status": "active",
            },
        ),
        (
            "interview_feedback",
            {
                "feedback_id": "INT-4099-CONFLICT",
                "employee_id": "EMP-4099",
                "interview_id": "INT-4099",
                "round": "technical-1",
                "interviewer_role": "SME",
                "overall_recommendation": "hire",
                "strengths": ["communication"],
                "improvement_areas": ["testing"],
                "ratings": {"communication": 4.0, "coding": 3.0},
                "comments": "Strong hire signal overall, but another panel member said do not hire.",
                "submitted_at": "2026-10-25T10:00:00",
            },
        ),
        (
            "appraisal",
            {
                "appraisal_id": "APR-4099-CONFLICT",
                "employee_id": "EMP-4099",
                "cycle": "2026-H1",
                "reviewer_id": "EMP-2001",
                "ratings": {"delivery": 5.0, "communication": 5.0},
                "summary": "Overall below expectations on delivery quality.",
                "promotion_recommendation": "promote_now",
                "effective_date": "2026-10-30",
            },
        ),
        (
            "assignment",
            {
                **{k: v for k, v in valid_employee.items()},
                "assignment_id": "ASG-4099-RETIRED",
                "employee_id": "EMP-4099",
                "type": "onboarding",
                "title": "Retired JD assignment",
                "brief_text": "Use the retired job description.",
                "current_stack": ["Java"],
                "target_stack": ["Java"],
                "start_date": "2026-11-09",
                "end_date": "2027-02-01",
                "manager_id": "EMP-2001",
                "urgency": "normal",
                "target_jd_id": "JD-SE1-v1",
                "status": "active",
            },
        ),
        (
            "learning_module",
            {
                "module_id": "MOD-4099-BAD",
                "title": "Invalid duration module",
                "description": "Negative duration should fail schema validation.",
                "provider": "Internal Academy",
                "duration_hours": -2,
                "level": "beginner",
                "competencies_covered": ["C-JAVA"],
                "delivery_mode": "self_paced",
                "language": "en",
                "version": "1.0",
                "status": "active",
                "effective_from": "2026-01-01",
                "track": "onboarding",
            },
        ),
        (
            "resume",
            {
                "resume_id": "RES-4099-LOWCONF",
                "employee_id": "EMP-4099",
                "document_id": "DOC-RES-4099",
                "source_file": "low_confidence_resume.txt",
                "parsed_text": "Ananya Rao. Java and Spring Boot.",
                "parsed_json": {"skills": ["Java"]},
                "years_experience": 1.0,
                "extraction_confidence": 0.42,
                "checksum": sha256_text("Ananya Rao. Java and Spring Boot."),
                "submitted_at": "2026-10-18T09:00:00",
            },
        ),
        (
            "week1_note",
            {
                "note_id": "W1-4099-CONFLICT",
                "employee_id": "EMP-4099",
                "author_role": "manager",
                "observed_date": "2026-10-28",
                "category": "scope_conflict",
                "note_text": "Kafka is both required and not required for the first release.",
                "linked_jd_id": "JD-SE1-v2",
                "reconciliation_status": "conflicts",
                "confidence": 0.6,
            },
        ),
        (
            "document",
            {
                "doc_id": "DOC-4099-PII",
                "doc_type": "onboarding_note",
                "employee_id": "EMP-4099",
                "title": "PII document",
                "text": "Email ananya.rao@example.com or call +91 9876543213. PAN ABCDE1234F.",
                "version": "1.0",
                "effective_date": "2026-10-28",
                "access_class": "restricted",
            },
        ),
    ]


def build_cycle_catalogue() -> tuple[list[LearningModule], list[ModulePrerequisite]]:
    modules = [
        LearningModule(
            module_id=f"MOD-CYCLE-{name}",
            title=f"Cycle module {name}",
            description="Malformed catalogue cycle fixture.",
            provider="Internal Academy",
            duration_hours=1.0,
            level="beginner",
            competencies_covered=["C-JAVA"],
            version="1.0",
            status="active",
            effective_from=date(2026, 1, 1),
            track="malformed",
        )
        for name in ("A", "B", "C")
    ]
    prerequisites = [
        ModulePrerequisite(module_id="MOD-CYCLE-A", prerequisite_module_id="MOD-CYCLE-B"),
        ModulePrerequisite(module_id="MOD-CYCLE-B", prerequisite_module_id="MOD-CYCLE-C"),
        ModulePrerequisite(module_id="MOD-CYCLE-C", prerequisite_module_id="MOD-CYCLE-A"),
    ]
    return modules, prerequisites
