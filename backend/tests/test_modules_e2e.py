"""End-to-end backend tests for Job Matching, Companies, Tech Test, and AI Career Recommendations."""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.cookies import CSRF_COOKIE_NAME, CSRF_HEADER_NAME
from app.db.seed_careers import seed_careers
from app.db.seed_placement import seed_placement


def _auth_headers(client: TestClient, email: str = "modules.tester@example.com") -> dict[str, str]:
    resp = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": "StrongPass!123",
            "full_name": "Module Tester",
        },
    )
    assert resp.status_code == 201, resp.text
    csrf = client.cookies.get(CSRF_COOKIE_NAME)
    assert csrf
    return {CSRF_HEADER_NAME: csrf, "Origin": "http://localhost:5173"}


def test_job_matching_lists_and_filters_jobs(client: TestClient, db_session: Session) -> None:
    seed_placement(db_session)
    _auth_headers(client, email="jobs.tester@example.com")

    resp = client.get("/api/placement/jobs")
    assert resp.status_code == 200, resp.text
    jobs = resp.json()
    assert isinstance(jobs, list)
    assert len(jobs) > 0
    first = jobs[0]
    assert "title" in first
    assert "company_name" in first
    assert "location" in first

    # Filter by query
    resp_q = client.get("/api/placement/jobs", params={"q": first["title"][:4]})
    assert resp_q.status_code == 200


def test_companies_lists_records(client: TestClient, db_session: Session) -> None:
    seed_placement(db_session)
    _auth_headers(client, email="companies.tester@example.com")

    resp = client.get("/api/placement/companies")
    assert resp.status_code == 200, resp.text
    companies = resp.json()
    assert isinstance(companies, list)
    assert len(companies) > 0
    assert "name" in companies[0]
    assert "industry" in companies[0]


def test_tech_assessments_list_and_submit(client: TestClient, db_session: Session) -> None:
    seed_placement(db_session)
    headers = _auth_headers(client, email="techtest.tester@example.com")

    resp = client.get("/api/placement/assessments")
    assert resp.status_code == 200, resp.text
    tests = resp.json()
    assert isinstance(tests, list)
    assert len(tests) > 0

    first_test = tests[0]
    assert "questions" in first_test
    assert len(first_test["questions"]) > 0
    # Ensure correct answers are not leaked before submission
    for q in first_test["questions"]:
        assert "correct_answer" not in q

    answers = {str(i): "A" for i in range(len(first_test["questions"]))}
    submit_resp = client.post(
        f"/api/placement/assessments/{first_test['id']}/submit",
        json={"answers": answers},
        headers=headers,
    )
    assert submit_resp.status_code == 200, submit_resp.text
    result = submit_resp.json()
    assert "score_percent" in result
    assert "earned_points" in result
    assert "total_points" in result


def test_career_recommendations_generate_and_fetch(client: TestClient, db_session: Session) -> None:
    seed_careers(db_session)
    headers = _auth_headers(client, email="recs.tester@example.com")

    gen_resp = client.post("/api/recommendations/generate", headers=headers)
    assert gen_resp.status_code == 201, gen_resp.text
    data = gen_resp.json()
    assert "recommendations" in data
    assert len(data["recommendations"]) > 0
    first = data["recommendations"][0]
    assert "career_title" in first
    assert "match_score" in first
    assert "rationale" in first

    get_resp = client.get("/api/recommendations")
    assert get_resp.status_code == 200, get_resp.text
    assert len(get_resp.json()["recommendations"]) > 0
