"""End-to-end workflow test: the full student journey through the backend."""
from __future__ import annotations

from tests.conftest import SAMPLE_RESUME, make_docx


def _onboard(client):
    payload = {
        "display_name": "Asha Verma",
        "degree": "BCA",
        "institution": "Bangalore University",
        "graduation_year": 2024,
        "experience_years": 0,
        "target_roles": ["Data Analyst", "SQL Developer"],
        "preferred_cities": ["Bengaluru", "Remote"],
        "work_mode": "HYBRID",
        "employment_preference": "FULL_TIME",
        "mark_onboarding_complete": True,
    }
    r = client.patch("/api/v1/users/me", json=payload)
    assert r.status_code == 200, r.text
    assert r.json()["user"]["onboarding_completed"] is True
    return r.json()


def test_full_student_workflow(client, student):
    # 1. register + 2. onboarding
    _onboard(client)

    # 3. upload resume
    files = {
        "file": (
            "resume.docx",
            make_docx(SAMPLE_RESUME),
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
    }
    r = client.post("/api/v1/resumes", files=files)
    assert r.status_code == 201, r.text
    resume = r.json()
    assert resume["extraction_status"] == "COMPLETED"
    resume_id = resume["id"]

    # 4. Skill Twin should contain extracted skills
    r = client.get("/api/v1/skill-twin")
    assert r.status_code == 200
    twin = r.json()
    names = {s["name"] for s in twin["skills"]}
    assert "SQL" in names and "Python" in names
    assert twin["summary"]["total_skills"] >= 3

    # 5. edit the extracted resume (review/correct)
    edited = resume["extracted"]
    edited["summary"] = "BCA graduate focused on data analysis."
    r = client.patch(f"/api/v1/resumes/{resume_id}", json=edited)
    assert r.status_code == 200, r.text

    # 6. load clearly-labelled demo vacancies
    r = client.post("/api/v1/jobs/sync-demo")
    assert r.status_code == 200, r.text
    assert r.json()["imported"] >= 1

    # 7. search jobs
    r = client.get("/api/v1/jobs", params={"q": "SQL", "include_demo": True})
    assert r.status_code == 200
    jobs = r.json()["items"]
    assert len(jobs) >= 1
    assert all(j["is_demo"] for j in jobs)
    job_id = jobs[0]["id"]

    # 8. generate a match
    r = client.post(f"/api/v1/jobs/{job_id}/match")
    assert r.status_code == 200, r.text
    match = r.json()
    assert 0 <= match["overall_score"] <= 100
    assert match["scoring_model_version"] == "1.0"
    assert len(match["components"]) == 5
    assert match["eligibility_status"]

    # 9. job detail
    r = client.get(f"/api/v1/jobs/{job_id}")
    assert r.status_code == 200
    detail = r.json()
    assert detail["is_demo"] is True
    assert detail["source_key"] == "mock"

    # 10. complete a SQL assessment
    r = client.get("/api/v1/assessments")
    assert r.status_code == 200
    assessments = r.json()
    basics = next(a for a in assessments if a["difficulty"] == "BEGINNER")
    correct_query = (
        "SELECT name, salary FROM employees WHERE salary >= 50000 ORDER BY salary DESC"
    )
    r = client.post(f"/api/v1/assessments/{basics['id']}/submit", json={"query": correct_query})
    assert r.status_code == 200, r.text
    result = r.json()
    assert result["passed"] is True
    assert result["skill_updated"] is True
    assert result["matches_recalculated"] >= 1

    # 11. Skill Twin now shows SQL as assessment-verified
    r = client.get("/api/v1/skill-twin")
    sql_skill = next(s for s in r.json()["skills"] if s["name"] == "SQL")
    assert sql_skill["status"] == "ASSESSMENT_VERIFIED"
    assert sql_skill["assessments_passed"] >= 1

    # 12. save the job and track an application
    r = client.post("/api/v1/saved-jobs", json={"job_id": job_id})
    assert r.status_code == 201, r.text
    r = client.post("/api/v1/applications", json={"job_id": job_id, "status": "SAVED"})
    assert r.status_code == 201, r.text
    application_id = r.json()["id"]

    # 13. update application status
    r = client.patch(f"/api/v1/applications/{application_id}", json={"status": "APPLIED"})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "APPLIED"
    assert r.json()["applied_at"] is not None

    # 14. persistence after "reload"
    r = client.get("/api/v1/applications")
    assert any(a["id"] == application_id and a["status"] == "APPLIED" for a in r.json())

    # dashboard aggregates real values
    r = client.get("/api/v1/dashboard")
    assert r.status_code == 200
    dash = r.json()
    assert dash["counts"]["applications"] >= 1
    assert dash["skill_twin"]["summary"]["total_skills"] >= 3

    # recommendations derive from real matches
    r = client.get("/api/v1/recommendations?refresh=true")
    assert r.status_code == 200


def test_resume_rejects_invalid_file(client, student):
    _onboard(client)
    files = {"file": ("evil.pdf", b"not a real pdf", "application/pdf")}
    r = client.post("/api/v1/resumes", files=files)
    assert r.status_code == 422


def test_resume_rejects_unsupported_extension(client, student):
    _onboard(client)
    files = {"file": ("script.exe", b"MZ\x90\x00", "application/octet-stream")}
    r = client.post("/api/v1/resumes", files=files)
    assert r.status_code == 422


def test_user_cannot_access_other_users_resume(client, student):
    _onboard(client)
    files = {"file": ("resume.docx", make_docx(SAMPLE_RESUME),
                      "application/vnd.openxmlformats-officedocument.wordprocessingml.document")}
    r = client.post("/api/v1/resumes", files=files)
    resume_id = r.json()["id"]
    # New user
    import uuid

    other_email = f"other_{uuid.uuid4().hex[:8]}@example.com"
    client.post("/api/v1/auth/register",
                json={"email": other_email, "password": "Password123", "full_name": "Other"})
    r = client.get(f"/api/v1/resumes/{resume_id}")
    assert r.status_code == 404
