from __future__ import annotations

from fastapi.testclient import TestClient


def test_api_end_to_end(api_app):
    with TestClient(api_app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["employees"] == 11

        cases = client.get("/demo/cases").json()
        assert len(cases) == 3
        onboarding = cases[0]
        assert onboarding["plan"]["plan_id"] == "PLAN-EMP-1001-ONBOARDING-v1"
        assert onboarding["plan"]["total_hours"] == 70.0
        timeline = onboarding["timelines"][0]
        assert timeline["diff"]["new_end_date"] == "2027-08-06"

        approved = client.post(
            f"/timelines/{timeline['timeline_id']}/approve",
            json={"comments": "approved in test"},
            headers={"X-Actor-Id": "EMP-7001", "X-Actor-Role": "lnd_partner"},
        )
        assert approved.status_code == 200
        assert approved.json()["plan_version"] == 2
        assert approved.json()["end_date"] == "2027-08-06"

        plan = client.get("/plans/PLAN-EMP-1001-ONBOARDING-v1")
        assert plan.status_code == 200
        assert plan.json()["status"] == "approved"

        rolled = client.post(
            "/plans/PLAN-EMP-1001-ONBOARDING-v1/rollback",
            json={"version": 1, "comments": "rollback in test"},
            headers={"X-Actor-Id": "EMP-7001", "X-Actor-Role": "lnd_partner"},
        )
        assert rolled.status_code == 200
        assert rolled.json()["plan_version"] == 3
        assert rolled.json()["end_date"] == "2027-01-29"

        retried = client.post(
            "/schedules/retry",
            headers={"X-Actor-Id": "EMP-7001", "X-Actor-Role": "lnd_partner"},
        )
        assert retried.status_code == 200
        assert retried.json() == []

        forbidden = client.get(
            "/plans/PLAN-EMP-2045-PROMOTION-v1",
            headers={"X-Actor-Id": "EMP-1001", "X-Actor-Role": "employee"},
        )
        assert forbidden.status_code == 403

        quality = client.get("/quality/summary")
        assert quality.status_code == 200
        assert quality.json()["totals"]["QUARANTINE"] == 12

        quarantine_forbidden = client.get(
            "/quality/quarantine",
            headers={"X-Actor-Id": "EMP-1001", "X-Actor-Role": "employee"},
        )
        assert quarantine_forbidden.status_code == 403
        quarantine = client.get(
            "/quality/quarantine",
            headers={"X-Actor-Id": "EMP-7001", "X-Actor-Role": "data_steward"},
        )
        assert quarantine.status_code == 200
        assert len(quarantine.json()) == 12

        fairness_forbidden = client.get(
            "/governance/fairness",
            headers={"X-Actor-Id": "EMP-2001", "X-Actor-Role": "manager"},
        )
        assert fairness_forbidden.status_code == 403
        fairness = client.get(
            "/governance/fairness",
            headers={"X-Actor-Id": "EMP-7001", "X-Actor-Role": "lnd_partner"},
        )
        assert fairness.status_code == 200

        manifest = client.get(
            "/versions/manifest",
            headers={"X-Actor-Id": "EMP-8001", "X-Actor-Role": "auditor"},
        )
        assert manifest.status_code == 200
        assert manifest.json()["dataset"]["version"] == "v1"
        assert len(manifest.json()["feature_definitions"]) == 24

        search = client.post(
            "/documents/search",
            json={"query": "Spring Boot", "n_results": 3},
            headers={"X-Actor-Id": "EMP-1001", "X-Actor-Role": "employee"},
        )
        assert search.status_code == 200
        assert all(
            result["metadata"]["access_class"] == "internal" for result in search.json()
        )

        drift = client.get(
            "/observability/drift",
            headers={"X-Actor-Id": "EMP-8001", "X-Actor-Role": "auditor"},
        )
        assert drift.status_code == 200
        assert all(metric["status"] == "STABLE" for metric in drift.json())


def test_api_emits_schedule_event(api_app):
    with TestClient(api_app) as client:
        response = client.post(
            "/schedules/events",
            json={
                "employee_id": "EMP-2045",
                "plan_id": "PLAN-EMP-2045-PROMOTION-v1",
                "effective_from": "2027-01-04",
                "weekly_learning_hours": 2.0,
                "reason": "reduced_learning_capacity",
            },
            headers={"X-Actor-Id": "EMP-7001", "X-Actor-Role": "lnd_partner"},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "PROCESSED"
        assert body["timeline"]["diff"]["feasibility"]["status"] == "FEASIBLE"
