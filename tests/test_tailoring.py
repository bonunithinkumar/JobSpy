import pytest
from unittest.mock import patch
from src.schemas.jd import JobAnalysis
from src.schemas.project import ProjectDraft
from src.schemas.matching import UserProfile, MatchResult
from src.schemas.tailoring import TailoredResumeContent, TailoredSummary, TailoredBullet, TailoredProject
from src.services.tailoring.tailor import ResumeTailor

@pytest.fixture
def mock_user_profile():
    return UserProfile(
        target_roles=["Machine Learning Engineer", "Data Scientist"],
        experience_years=2.0,
        skills=["Python", "SQL", "FastAPI", "Docker", "Machine Learning", "XGBoost"],
        projects=[
            ProjectDraft(
                name="Customer Churn",
                problem_statement="Predict churn",
                solution="XGBoost model",
                tech_stack=["Python", "XGBoost", "FastAPI", "Docker"],
                procedure="Data cleaning, modeling, deployment",
                results="91% F1 score",
                keywords=["predictive modeling"]
            )
        ]
    )

@pytest.fixture
def mock_ml_jd():
    return JobAnalysis(
        job_title="Machine Learning Engineer",
        required_skills=["Python", "Machine Learning", "SQL", "PyTorch"],
        preferred_skills=["AWS", "Docker", "Kubernetes"],
        keywords=["deployment", "optimization"],
        responsibilities=["Build ML models", "Deploy to AWS"]
    )

@pytest.fixture
def mock_match_result():
    return MatchResult(
        overall_match_score=80.0,
        deterministic_score=75.0,
        llm_score=85.0,
        role_fit=90.0,
        skill_match=80.0,
        experience_fit=100.0,
        location_fit=100.0,
        preference_fit=100.0,
        recommendation="Strong Match",
        explanation="Good fit.",
        confidence="High"
    )

@pytest.fixture
def mock_llm_response():
    return TailoredResumeContent(
        summary=TailoredSummary(text="ML Engineer with Python and Machine Learning skills.", source_facts=["profile.skills"]),
        skills={"Languages": ["Python", "SQL"]},
        experience=[],
        projects=[
            TailoredProject(
                project_name="Customer Churn",
                bullets=[TailoredBullet(text="Built XGBoost model achieving 91% F1 score.", source_facts=["project_1.results"])]
            )
        ],
        education=[],
        certifications=[],
        coursework=[],
        achievements=[],
        other_sections={}
    )

def test_keyword_mapper(mock_ml_jd, mock_user_profile):
    tailor = ResumeTailor()
    kw_map = tailor.mapper.map_keywords(mock_ml_jd, mock_user_profile)
    
    assert "Python" in kw_map["supported_terms"]
    assert "Machine Learning" in kw_map["supported_terms"]
    assert "Docker" in kw_map["supported_terms"]
    assert "SQL" in kw_map["supported_terms"]
    
    assert "PyTorch" in kw_map["unsupported_terms"]
    assert "AWS" in kw_map["unsupported_terms"]
    assert "Kubernetes" in kw_map["unsupported_terms"]

@patch("src.services.tailoring.llm_tailor.call_ai")
def test_tailor_orchestrator(mock_call_ai, mock_ml_jd, mock_user_profile, mock_match_result, mock_llm_response):
    mock_call_ai.return_value = mock_llm_response
    
    tailor = ResumeTailor()
    result = tailor.tailor_resume(
        job=mock_ml_jd,
        user=mock_user_profile,
        match_result=mock_match_result,
        top_projects=mock_user_profile.projects
    )
    
    # Check that ATS optimizer correctly detected exclusions
    assert "PyTorch" in result.ats_analysis.unsupported_terms_excluded
    assert "AWS" in result.ats_analysis.unsupported_terms_excluded
    assert "Kubernetes" in result.ats_analysis.unsupported_terms_excluded
    
    # Check that the LLM response is wrapped correctly
    assert result.resume_content.summary.text == "ML Engineer with Python and Machine Learning skills."
    
    # Check coverage calculation
    # Required: Python, Machine Learning, SQL, PyTorch (4 total). User has Python, ML, SQL (3).
    # Coverage = 75.0%
    assert result.ats_analysis.required_skill_coverage == 75.0
    
    # Preferred: AWS, Docker, Kubernetes (3 total). User has Docker (1).
    # Since 'Docker' is not in the generated mock text, coverage is 0.0%
    assert result.ats_analysis.preferred_skill_coverage == 0.0

@patch("src.services.tailoring.llm_tailor.call_ai")
def test_ats_optimizer_hallucination_detection(mock_call_ai, mock_ml_jd, mock_user_profile, mock_match_result):
    # Create a malicious LLM response that hallucinates "AWS" and "PyTorch"
    malicious_response = TailoredResumeContent(
        summary=TailoredSummary(text="I am an AWS and PyTorch expert.", source_facts=[]),
        skills={"Cloud": ["AWS"], "Deep Learning": ["PyTorch"]},
        experience=[],
        projects=[],
        education=[],
        certifications=[],
        coursework=[],
        achievements=[],
        other_sections={},
        supported_keywords_used=[],
        supported_keywords_not_used=[],
        unsupported_keywords=[],
        contextual_keywords_used=[]
    )
    
    mock_call_ai.return_value = malicious_response
    
    tailor = ResumeTailor()
    result = tailor.tailor_resume(
        job=mock_ml_jd,
        user=mock_user_profile,
        match_result=mock_match_result,
        top_projects=[]
    )
    
    # The ATS optimizer should flag AWS and PyTorch as unsupported claims detected
    assert "AWS" in result.ats_analysis.unsupported_claims_detected
    assert "PyTorch" in result.ats_analysis.unsupported_claims_detected
