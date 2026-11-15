import pytest
from unittest.mock import patch
from src.schemas.project import ProjectDraft
from src.schemas.matching import UserProfile
from src.schemas.tailoring import TailoredResumeContent, TailoredSummary, TailoredBullet, TailoredProject, TailoredExperience, TailoringResult, ATSOptimizationResult
from src.schemas.validation import FactCheckResult, ValidationStatus
from src.services.validation.fact_checker import FactChecker, SemanticValidationRequest

@pytest.fixture
def base_user():
    return UserProfile(
        target_roles=["ML Engineer"],
        experience_years=2.0,
        skills=["Python", "XGBoost", "FastAPI"],
        certifications=["AWS Certified Developer"],
        projects=[
            ProjectDraft(
                name="Customer Churn",
                problem_statement="Predict churn",
                solution="XGBoost model",
                tech_stack=["Python", "XGBoost", "FastAPI"],
                procedure="Data cleaning, modeling, deployment",
                results="91% F1 score, $5M saved"
            )
        ]
    )

@pytest.fixture
def ats_mock():
    return ATSOptimizationResult(
        important_jd_terms=[], supported_terms=[], supported_terms_used=[],
        supported_terms_not_used=[], unsupported_terms_excluded=[], required_terms_missing=[],
        preferred_terms_missing=[], unsupported_claims_detected=[], required_skill_coverage=100.0,
        preferred_skill_coverage=100.0, keyword_overuse_flags=[], structural_flags=[]
    )

def test_valid_resume(base_user, ats_mock):
    content = TailoredResumeContent(
        summary=TailoredSummary(text="ML Engineer with Python.", source_facts=[]),
        skills={"Languages": ["Python", "XGBoost", "FastAPI"]},
        experience=[],
        certifications=["AWS Certified Developer"],
        projects=[
            TailoredProject(
                project_name="Customer Churn",
                bullets=[TailoredBullet(text="Built XGBoost model achieving 91% F1 score.", source_facts=[])]
            )
        ],
        education=[], coursework=[], achievements=[], other_sections={}
    )
    result = TailoringResult(resume_content=content, ats_analysis=ats_mock)
    
    checker = FactChecker()
    val = checker.validate(result, base_user)
    
    assert val.status == ValidationStatus.PASS
    assert len(val.issues) == 0

@patch("src.services.validation.fact_checker.call_ai")
def test_valid_paraphrasing(mock_call_ai, base_user, ats_mock):
    # If a number is structurally different but semantically identical, LLM fallback is called.
    # We mock LLM to say it is supported.
    mock_call_ai.return_value = SemanticValidationRequest(is_supported=True, reason="5 million is $5M")
    
    content = TailoredResumeContent(
        summary=TailoredSummary(text="ML Engineer with Python.", source_facts=[]),
        skills={"Languages": ["Python"]},
        experience=[],
        certifications=[],
        projects=[
            TailoredProject(
                project_name="Customer Churn",
                bullets=[TailoredBullet(text="Saved 5 million dollars.", source_facts=[])]
            )
        ],
        education=[], coursework=[], achievements=[], other_sections={}
    )
    result = TailoringResult(resume_content=content, ats_analysis=ats_mock)
    
    checker = FactChecker()
    val = checker.validate(result, base_user)
    
    assert val.status == ValidationStatus.PASS

def test_unsupported_technology(base_user, ats_mock):
    content = TailoredResumeContent(
        summary=TailoredSummary(text="ML Engineer", source_facts=[]),
        skills={"Cloud": ["AWS"]}, # AWS is NOT in user's skills or project tech stack
        experience=[],
        certifications=[],
        projects=[],
        education=[], coursework=[], achievements=[], other_sections={}
    )
    result = TailoringResult(resume_content=content, ats_analysis=ats_mock)
    
    checker = FactChecker()
    val = checker.validate(result, base_user)
    
    assert val.status == ValidationStatus.FAIL
    assert "AWS" in val.unsupported_technologies

@patch("src.services.validation.fact_checker.call_ai")
def test_changed_metric(mock_call_ai, base_user, ats_mock):
    mock_call_ai.return_value = SemanticValidationRequest(is_supported=False, reason="97 is not 91")
    
    content = TailoredResumeContent(
        summary=TailoredSummary(text="ML Engineer", source_facts=[]),
        skills={"Languages": ["Python"]},
        experience=[],
        certifications=[],
        projects=[
            TailoredProject(
                project_name="Customer Churn",
                bullets=[TailoredBullet(text="Achieved 97% F1 score.", source_facts=[])] # Source says 91%
            )
        ],
        education=[], coursework=[], achievements=[], other_sections={}
    )
    result = TailoringResult(resume_content=content, ats_analysis=ats_mock)
    
    checker = FactChecker()
    val = checker.validate(result, base_user)
    
    assert val.status == ValidationStatus.FAIL
    assert "97" in val.unsupported_numbers

def test_fabricated_certification(base_user, ats_mock):
    content = TailoredResumeContent(
        summary=TailoredSummary(text="ML Engineer", source_facts=[]),
        skills={"Languages": ["Python"]},
        experience=[],
        certifications=["AWS Certified Developer", "Azure Fundamentals"], # Azure is fabricated
        projects=[],
        education=[], coursework=[], achievements=[], other_sections={}
    )
    result = TailoringResult(resume_content=content, ats_analysis=ats_mock)
    
    checker = FactChecker()
    val = checker.validate(result, base_user)
    
    assert val.status == ValidationStatus.FAIL
    assert "Azure Fundamentals" in val.unsupported_certifications


def test_project_metrics_recognized(ats_mock):
    # Tests that genuine metrics in project.metrics are recognized without being flagged as hallucinations
    user = UserProfile(
        target_roles=["Backend Engineer"],
        skills=["Python"],
        projects=[
            ProjectDraft(
                name="API Gateway",
                problem_statement="High latency",
                solution="Redis caching",
                tech_stack=["Python", "Redis"],
                procedure="Implemented caching layer",
                results="Latency reduced",
                metrics=["40% latency reduction", "99.9% uptime", "10000 req/sec"]
            )
        ]
    )
    content = TailoredResumeContent(
        summary=TailoredSummary(text="Backend Engineer", source_facts=[]),
        skills={"Languages": ["Python", "Redis"]},
        experience=[],
        certifications=[],
        projects=[
            TailoredProject(
                project_name="API Gateway",
                bullets=[TailoredBullet(text="Maintained 99.9% uptime and achieved 40% latency reduction serving 10000 req/sec.", source_facts=[])]
            )
        ],
        education=[], coursework=[], achievements=[], other_sections={}
    )
    result = TailoringResult(resume_content=content, ats_analysis=ats_mock)
    checker = FactChecker()
    val = checker.validate(result, user)
    assert val.status == ValidationStatus.PASS
    assert len(val.unsupported_numbers) == 0


def test_project_keywords_recognized(ats_mock):
    # Tests that keywords in project.keywords are recognized in technologies/skills
    user = UserProfile(
        target_roles=["ML Engineer"],
        skills=["Python"],
        projects=[
            ProjectDraft(
                name="NLP Classifier",
                problem_statement="Text classification",
                solution="Transformer model",
                tech_stack=["Python"],
                procedure="Trained model",
                results="High accuracy",
                keywords=["PyTorch", "HuggingFace", "BERT"]
            )
        ]
    )
    content = TailoredResumeContent(
        summary=TailoredSummary(text="ML Engineer", source_facts=[]),
        skills={"ML Frameworks": ["PyTorch", "HuggingFace"]},
        experience=[],
        certifications=[],
        projects=[],
        education=[], coursework=[], achievements=[], other_sections={}
    )
    result = TailoringResult(resume_content=content, ats_analysis=ats_mock)
    checker = FactChecker()
    val = checker.validate(result, user)
    assert val.status == ValidationStatus.PASS
    assert len(val.unsupported_technologies) == 0


@patch("src.services.validation.fact_checker.call_ai")
def test_semantic_ambiguity_failure_routes_to_review(mock_call_ai, base_user, ats_mock):
    # When call_ai raises an exception (network timeout or error), FactChecker must not crash
    # and should transition to REVIEW state.
    mock_call_ai.side_effect = Exception("Groq network timeout")
    
    content = TailoredResumeContent(
        summary=TailoredSummary(text="ML Engineer", source_facts=[]),
        skills={"Languages": ["Python"]},
        experience=[],
        certifications=[],
        projects=[
            TailoredProject(
                project_name="Customer Churn",
                bullets=[TailoredBullet(text="Cut operational costs by roughly 75%.", source_facts=[])]
            )
        ],
        education=[], coursework=[], achievements=[], other_sections={}
    )
    result = TailoringResult(resume_content=content, ats_analysis=ats_mock)
    checker = FactChecker()
    val = checker.validate(result, base_user)
    
    assert val.status == ValidationStatus.REVIEW
    assert len(val.uncertain_claims) > 0
    assert "service error" in val.uncertain_claims[0]


@patch("src.services.validation.fact_checker.call_ai")
def test_semantic_uncertainty_routes_to_review(mock_call_ai, base_user, ats_mock):
    # When semantic validation returns is_uncertain=True, it should reach REVIEW
    mock_call_ai.return_value = SemanticValidationRequest(
        is_supported=False,
        is_uncertain=True,
        reason="Claimed 80% improvement cannot be fully confirmed from qualitative description."
    )
    
    content = TailoredResumeContent(
        summary=TailoredSummary(text="ML Engineer", source_facts=[]),
        skills={"Languages": ["Python"]},
        experience=[],
        certifications=[],
        projects=[
            TailoredProject(
                project_name="Customer Churn",
                bullets=[TailoredBullet(text="Achieved 80% customer retention boost.", source_facts=[])]
            )
        ],
        education=[], coursework=[], achievements=[], other_sections={}
    )
    result = TailoringResult(resume_content=content, ats_analysis=ats_mock)
    checker = FactChecker()
    val = checker.validate(result, base_user)
    
    assert val.status == ValidationStatus.REVIEW
    assert len(val.uncertain_claims) > 0
    assert "ambiguous" in val.uncertain_claims[0]


def test_validate_latex_passing(base_user):
    latex = r"""
    \documentclass{article}
    \begin{document}
    \section{Experience}
    \begin{itemize}
        \item Developed XGBoost model in Python with FastAPI, achieving 91% F1 score and saving $5M.
    \end{itemize}
    \end{document}
    """
    checker = FactChecker()
    val = checker.validate_latex(latex, base_user)
    assert val.status == ValidationStatus.PASS
    assert len(val.issues) == 0


@patch("src.services.validation.fact_checker.call_ai")
def test_validate_latex_unsupported_metrics(mock_call_ai, base_user):
    mock_call_ai.return_value = SemanticValidationRequest(
        is_supported=False,
        is_uncertain=False,
        reason="The 99.9% uptime metric is not found in the user facts."
    )
    latex = r"""
    \documentclass{article}
    \begin{document}
    \section{Projects}
    \begin{itemize}
        \item Delivered 99.9% uptime across all production inference endpoints.
    \end{itemize}
    \end{document}
    """
    checker = FactChecker()
    val = checker.validate_latex(latex, base_user)
    assert val.status == ValidationStatus.FAIL
    assert len(val.unsupported_numbers) > 0
    assert "99.9" in val.unsupported_numbers
    assert len(val.issues) > 0


