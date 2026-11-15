import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock

from src.api.main import app
from src.schemas.project import ProjectDraft
from src.schemas.jd import JobAnalysis
from src.schemas.matching import UserProfile, MatchResult
from src.schemas.selection import ProjectRelevanceResult
from src.schemas.tailoring import TailoringResult, TailoredResumeContent, TailoredSummary, ATSOptimizationResult
from src.schemas.validation import FactCheckResult, ValidationStatus
from src.database.models import Project

from datetime import datetime

client = TestClient(app)

# Dummy Data
mock_project_db = Project(
    id=1,
    name="Test Project",
    problem_statement="Problem",
    solution="Solution",
    tech_stack=["Python"],
    procedure="Procedure",
    results="Results",
    created_at=datetime.utcnow(),
    updated_at=datetime.utcnow()
)

mock_project_draft = ProjectDraft(
    name="Test Project",
    problem_statement="Problem",
    solution="Solution",
    tech_stack=["Python"],
    procedure="Procedure",
    results="Results"
)

mock_jd = JobAnalysis(
    job_title="ML Engineer",
    company_name="Tech Corp",
    required_skills=["Python", "SQL"]
)

mock_user = UserProfile(
    target_roles=["ML Engineer"],
    experience_years=2.0,
    skills=["Python", "SQL"],
    projects=[mock_project_draft]
)

mock_match_result = MatchResult(
    overall_match_score=90.0,
    deterministic_score=90.0,
    llm_score=None,
    role_fit=100.0,
    skill_match=100.0,
    experience_fit=100.0,
    location_fit=100.0,
    preference_fit=100.0,
    matched_required_skills=["Python", "SQL"],
    missing_required_skills=[],
    matched_preferred_skills=[],
    missing_preferred_skills=[],
    contextual_matches=[],
    strengths=[],
    gaps=[],
    confidence="High",
    recommendation="Strong match",
    explanation="Great fit"
)

mock_selection_result = ProjectRelevanceResult(
    project_name="Test Project",
    final_relevance_score=95.0,
    deterministic_score=95.0,
    llm_score=None,
    skill_relevance=90.0,
    technology_relevance=90.0,
    responsibility_relevance=90.0,
    domain_relevance=90.0,
    problem_solution_relevance=90.0,
    methodology_relevance=90.0,
    evidence_strength="Strong",
    matched_required_requirements=[],
    matched_preferred_requirements=[],
    contextual_matches=[],
    uncovered_requirements=[],
    confidence="High",
    explanation="Good",
    recommendation="Include"
)

mock_tailoring_result = TailoringResult(
    resume_content=TailoredResumeContent(
        summary=TailoredSummary(text="Hello", source_facts=[]),
        skills={}, experience=[], projects=[], education=[], certifications=[], coursework=[], achievements=[], other_sections={}
    ),
    ats_analysis=ATSOptimizationResult(
        important_jd_terms=[], supported_terms=[], supported_terms_used=[],
        supported_terms_not_used=[], unsupported_terms_excluded=[], required_terms_missing=[],
        preferred_terms_missing=[], unsupported_claims_detected=[], required_skill_coverage=100.0,
        preferred_skill_coverage=100.0, keyword_overuse_flags=[], structural_flags=[]
    )
)

mock_val_result = FactCheckResult(
    status=ValidationStatus.PASS,
    checked_items=10,
    issues=[],
    unsupported_technologies=[],
    unsupported_numbers=[],
    unsupported_experience=[],
    unsupported_certifications=[],
    unsupported_project_claims=[],
    uncertain_claims=[],
    recommendation="Good"
)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

@patch("src.services.profile_builder.ProjectService.list_projects")
def test_get_profile(mock_list):
    mock_list.return_value = [mock_project_db]
    response = client.get("/api/profile")
    assert response.status_code == 200
    data = response.json()
    assert "target_roles" in data
    assert len(data["projects"]) == 1

@patch("src.api.routers.projects.ProjectService.list_projects")
def test_list_projects(mock_list):
    mock_list.return_value = [mock_project_db]
    response = client.get("/api/projects")
    assert response.status_code == 200
    assert len(response.json()) == 1

@patch("src.api.routers.projects.ProjectService.get_project")
def test_get_project(mock_get):
    mock_get.return_value = mock_project_db
    response = client.get("/api/projects/1")
    assert response.status_code == 200
    assert response.json()["name"] == "Test Project"

@patch("src.api.routers.projects.ProjectService.create_project")
def test_create_project(mock_create):
    mock_create.return_value = mock_project_db
    response = client.post("/api/projects", json=mock_project_draft.model_dump())
    assert response.status_code == 200
    assert response.json()["id"] == 1

@patch("src.api.routers.projects.extract_text_from_file")
@patch("src.api.routers.projects.extract_projects_from_resume")
def test_extract_resume(mock_extract_projects, mock_extract_text):
    mock_extract_text.return_value = "dummy text"
    mock_extract_projects.return_value = [mock_project_draft]
    
    files = {'file': ('resume.txt', b"dummy content")}
    response = client.post("/api/projects/extract-from-resume", files=files)
    assert response.status_code == 200
    assert len(response.json()) == 1

@patch("src.api.routers.jd.extract_text_from_file")
@patch("src.api.routers.jd.analyze_jd")
def test_analyze_jd_text(mock_analyze, mock_extract):
    mock_analyze.return_value = mock_jd
    response = client.post("/api/jd/analyze", data={"text": "raw text jd"})
    assert response.status_code == 200
    assert response.json()["job_title"] == "ML Engineer"

@patch("src.api.routers.debug_tools.HybridMatcher.evaluate_job")
def test_matching(mock_eval):
    mock_eval.return_value = mock_match_result
    
    payload = {
        "job": mock_jd.model_dump(),
        "user": mock_user.model_dump()
    }
    response = client.post("/api/matching/analyze", json=payload)
    assert response.status_code == 200
    assert response.json()["overall_match_score"] == 90.0

@patch("src.api.routers.debug_tools.ProjectSelector.evaluate_projects")
def test_selection(mock_eval):
    mock_eval.return_value = [mock_selection_result]
    
    payload = {
        "job": mock_jd.model_dump(),
        "projects": [mock_project_draft.model_dump()]
    }
    response = client.post("/api/projects/select", json=payload)
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["final_relevance_score"] == 95.0

@patch("src.api.routers.debug_tools.ResumeTailor.tailor_resume")
def test_tailoring(mock_tailor):
    mock_tailor.return_value = mock_tailoring_result
    
    payload = {
        "job": mock_jd.model_dump(),
        "user": mock_user.model_dump(),
        "match_result": mock_match_result.model_dump(),
        "top_projects": [mock_project_draft.model_dump()]
    }
    response = client.post("/api/resumes/tailor", json=payload)
    assert response.status_code == 200
    assert response.json()["ats_analysis"]["required_skill_coverage"] == 100.0

@patch("src.api.routers.debug_tools.FactChecker.validate")
def test_fact_check(mock_validate):
    mock_validate.return_value = mock_val_result
    
    payload = {
        "tailoring_result": mock_tailoring_result.model_dump(),
        "user": mock_user.model_dump()
    }
    response = client.post("/api/resumes/fact-check", json=payload)
    assert response.status_code == 200
    assert response.json()["status"] == "PASS"

def test_delete_job_endpoint():
    from src.database.session import get_db
    from src.database.models import Job
    db = next(get_db())
    test_job = Job(
        title="Job to Delete",
        company="Delete Inc",
        complete_jd="Some description",
        status="NEW"
    )
    db.add(test_job)
    db.commit()
    db.refresh(test_job)
    j_id = test_job.id

    resp = client.delete(f"/api/jobs/{j_id}")
    assert resp.status_code == 200
    assert resp.json()["status"] == "deleted"

    # Verify not found
    get_resp = client.get(f"/api/jobs/{j_id}")
    assert get_resp.status_code == 404


def test_shortlist_toggle_and_list():
    from src.database.session import get_db
    from src.database.models import Job, DailyShortlist
    db = next(get_db())
    test_job = Job(
        title="AI Engineer Intern",
        company="Shortlist Inc",
        complete_jd="Internship role for ML Engineer.",
        status="MATCHED",
        match_score=88.5,
        is_shortlisted=False
    )
    db.add(test_job)
    db.commit()
    db.refresh(test_job)
    j_id = test_job.id

    try:
        # 1. Toggle ON
        resp = client.post(f"/api/jobs/{j_id}/shortlist")
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_shortlisted"] is True
        assert data["status"] == "MATCHED"

        # 2. Verify job appears in GET /api/jobs/shortlist
        list_resp = client.get("/api/jobs/shortlist")
        assert list_resp.status_code == 200
        shortlisted_jobs = list_resp.json()
        assert any(j["id"] == j_id for j in shortlisted_jobs)

        # 3. Toggle OFF
        resp2 = client.post(f"/api/jobs/{j_id}/shortlist")
        assert resp2.status_code == 200
        data2 = resp2.json()
        assert data2["is_shortlisted"] is False
    finally:
        # Clean up
        db.query(DailyShortlist).filter(DailyShortlist.job_id == j_id).delete()
        db.query(Job).filter(Job.id == j_id).delete()
        db.commit()


