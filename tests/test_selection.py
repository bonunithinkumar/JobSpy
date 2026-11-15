import pytest
from unittest.mock import patch

from src.schemas.jd import JobAnalysis
from src.schemas.project import ProjectDraft
from src.schemas.selection import LLMProjectRelevanceOutput
from src.services.selection.deterministic_relevance import DeterministicRelevanceEvaluator
from src.services.selection.selector import ProjectSelector

@pytest.fixture
def job_ml():
    return JobAnalysis(
        job_title="Machine Learning Engineer",
        required_skills=["Python", "Machine Learning", "SQL"],
        preferred_skills=["Docker", "AWS"],
        responsibilities=["Build predictive ML models", "Develop data pipelines", "Deploy ML services"],
        keywords=["machine learning", "python", "sql", "aws", "docker", "predictive"]
    )

@pytest.fixture
def project_highly_relevant():
    return ProjectDraft(
        name="Customer Churn Prediction",
        problem_statement="Predict churn",
        solution="ML classification pipeline",
        tech_stack=["Python", "XGBoost", "FastAPI"],
        procedure="Data preprocessing, feature engineering, model training, evaluation, API deployment",
        results="91% F1 Score",
        keywords=["predictive"]
    )

@pytest.fixture
def project_unrelated():
    return ProjectDraft(
        name="Portfolio Website",
        problem_statement="Build a website",
        solution="React frontend",
        tech_stack=["HTML", "CSS", "JavaScript"],
        procedure="Write code",
        results="Website deployed"
    )

@pytest.fixture
def project_partial():
    return ProjectDraft(
        name="Data Analysis",
        problem_statement="Analyze customer data",
        solution="Jupyter notebooks",
        tech_stack=["Python", "SQL"],
        procedure="Data analysis",
        results="Found insights"
    )

def test_deterministic_highly_relevant(job_ml, project_highly_relevant):
    evaluator = DeterministicRelevanceEvaluator()
    res = evaluator.evaluate(job_ml, project_highly_relevant)
    
    # Python is matched, XGBoost is not exact match for Machine Learning (deterministic limitation)
    assert "Python" in res["matched_required"]
    assert "Machine Learning" in res["missing_required"]
    # Keyword 'predictive' matches responsibility/keywords
    assert res["responsibility_relevance"] > 0
    assert res["deterministic_score"] > 0

def test_deterministic_unrelated(job_ml, project_unrelated):
    evaluator = DeterministicRelevanceEvaluator()
    res = evaluator.evaluate(job_ml, project_unrelated)
    
    assert res["skill_relevance"] == 0.0
    assert res["deterministic_score"] == 15.0

def test_hybrid_ranking_orchestrator(job_ml, project_highly_relevant, project_unrelated, project_partial):
    selector = ProjectSelector()
    
    mock_batch_eval = {
        "Customer Churn Prediction": LLMProjectRelevanceOutput(
            llm_score=95.0,
            responsibility_relevance=90.0,
            problem_solution_relevance=90.0,
            methodology_relevance=95.0,
            evidence_strength="Strong",
            contextual_matches=["Predictive modeling", "ML Service Deployment via FastAPI"],
            strengths=["Great ML project"],
            weaknesses=[],
            confidence="High",
            explanation="Excellent."
        ),
        "Data Analysis": LLMProjectRelevanceOutput(
            llm_score=60.0,
            responsibility_relevance=50.0,
            problem_solution_relevance=50.0,
            methodology_relevance=60.0,
            evidence_strength="Moderate",
            contextual_matches=[],
            strengths=[],
            weaknesses=[],
            confidence="Medium",
            explanation="Okay."
        ),
        "Portfolio Website": LLMProjectRelevanceOutput(
            llm_score=10.0,
            responsibility_relevance=0.0,
            problem_solution_relevance=0.0,
            methodology_relevance=0.0,
            evidence_strength="Weak",
            contextual_matches=[],
            strengths=[],
            weaknesses=["Unrelated tech stack"],
            confidence="High",
            explanation="Unrelated."
        )
    }

    with patch("src.services.selection.llm_relevance.LLMRelevanceEvaluator.evaluate_all", return_value=mock_batch_eval) as mock_call:
        results = selector.evaluate_projects(job_ml, [project_partial, project_highly_relevant, project_unrelated])
        
        # Verify evaluate_all was called EXACTLY ONCE with all 3 projects
        assert mock_call.call_count == 1
        call_projects = mock_call.call_args[0][1]
        assert len(call_projects) == 3

        # Ensure ranking order is correct
        assert len(results) == 3
        assert results[0].project_name == "Customer Churn Prediction"
        assert results[1].project_name == "Data Analysis"
        assert results[2].project_name == "Portfolio Website"
        
        # Ensure final score blends Deterministic(40) and LLM(60)
        assert results[0].llm_score == 95.0
        assert results[0].final_relevance_score > 60.0
        
        # Transferable logic
        assert "Predictive modeling" in results[0].contextual_matches

def test_hybrid_llm_fallback(job_ml, project_highly_relevant):
    selector = ProjectSelector()
    
    with patch("src.services.selection.llm_relevance.LLMRelevanceEvaluator.evaluate_all", return_value={}):
        results = selector.evaluate_projects(job_ml, [project_highly_relevant])
        
        assert len(results) == 1
        res = results[0]
        
        assert res.llm_score is None
        assert res.confidence == "Low"
        assert res.final_relevance_score == res.deterministic_score
        assert "falling back" in res.explanation.lower()

def test_single_call_batch_evaluation(job_ml, project_highly_relevant, project_unrelated, project_partial):
    """Verify that LLMRelevanceEvaluator makes only 1 call to call_ai for N projects."""
    from src.services.selection.llm_relevance import LLMRelevanceEvaluator
    from src.schemas.selection import MultiProjectRelevanceOutput, LLMProjectEvaluationItem

    evaluator = LLMRelevanceEvaluator()
    projects = [project_highly_relevant, project_unrelated, project_partial]

    mock_output = MultiProjectRelevanceOutput(
        evaluations=[
            LLMProjectEvaluationItem(
                project_name="Customer Churn Prediction",
                llm_score=92.0,
                responsibility_relevance=90.0,
                problem_solution_relevance=90.0,
                methodology_relevance=90.0,
                evidence_strength="Strong",
                confidence="High",
                explanation="Great"
            ),
            LLMProjectEvaluationItem(
                project_name="Portfolio Website",
                llm_score=15.0,
                responsibility_relevance=10.0,
                problem_solution_relevance=10.0,
                methodology_relevance=10.0,
                evidence_strength="Weak",
                confidence="High",
                explanation="Weak"
            ),
            LLMProjectEvaluationItem(
                project_name="Data Analysis",
                llm_score=65.0,
                responsibility_relevance=60.0,
                problem_solution_relevance=60.0,
                methodology_relevance=60.0,
                evidence_strength="Moderate",
                confidence="Medium",
                explanation="Moderate"
            ),
        ]
    )

    with patch("src.services.selection.llm_relevance.call_ai", return_value=mock_output) as mock_ai:
        res = evaluator.evaluate_all(job_ml, projects)
        
        # Verify call_ai was called EXACTLY ONCE for all 3 projects
        assert mock_ai.call_count == 1
        assert "Customer Churn Prediction" in res
        assert "Portfolio Website" in res
        assert "Data Analysis" in res
        assert res["Customer Churn Prediction"].llm_score == 92.0

