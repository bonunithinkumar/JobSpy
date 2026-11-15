import pytest
from unittest.mock import patch, MagicMock
from pydantic import ValidationError
import json
from src.services.jd_analyzer import analyze_jd
from src.schemas.jd import JobAnalysis
from src.services.ai import call_ai
from src.config import GROQ_MODEL

def read_fixture(name):
    with open(f"tests/fixtures/jd/{name}", "r") as f:
        return f.read()

def test_ml_engineer_jd():
    # Covers: 1 (ML Engineer), 5 ("0-2 years"), 7 (remote), 9 (required AND preferred)
    text = read_fixture("1_ml_engineer.txt")
    result = analyze_jd(text)
    
    assert result.job_title == "Machine Learning Engineer"
    assert result.remote_status and result.remote_status.lower() == "remote"
    assert result.experience_min_years == 0
    assert result.experience_max_years == 2
    
    assert "Python" in result.required_skills
    assert "Machine Learning" in result.required_skills
    assert "PyTorch" in result.required_skills
    
    assert "AWS" in result.preferred_skills
    assert "Docker" in result.preferred_skills
    
    # Check that it didn't invent Kubernetes or CUDA
    all_skills = [s.lower() for s in result.required_skills + result.preferred_skills]
    assert "kubernetes" not in all_skills
    assert "cuda" not in all_skills
    
    # Assert qualifications and certs
    assert len(result.qualifications) > 0
    
def test_software_engineer_jd():
    # Covers: 2 (Software Engineer), 6 ("2+ years"), 8 (hybrid)
    text = read_fixture("2_software_engineer.txt")
    result = analyze_jd(text)
    
    assert "Software Engineer" in result.job_title
    assert result.experience_min_years == 2
    assert result.experience_max_years is None
    assert result.remote_status and result.remote_status.lower() == "hybrid"
    
    assert "Java" in result.required_skills
    assert "React" in result.preferred_skills

def test_data_scientist_jd():
    # Covers: 3 (Data Scientist), 4 (no explicit experience), 11 (no education req)
    text = read_fixture("3_data_scientist.txt")
    result = analyze_jd(text)
    
    assert "Data Scientist" in result.job_title
    assert result.experience_min_years == 0
    assert result.experience_max_years is None
    
    assert "Tableau" in result.preferred_skills
    assert len(result.education_requirements) == 0

def test_messy_formatting_jd():
    # Covers: 13 (messy formatting)
    text = read_fixture("4_messy.txt")
    result = analyze_jd(text)
    
    assert "Backend Dev" in result.job_title or "Backend" in result.job_title
    assert result.experience_min_years == 5
    assert "Node.js" in result.required_skills

def test_unsupported_technologies_not_added():
    # Covers: 16 (Ensuring unsupported tech NOT added)
    text = """
    We need an AI Engineer.
    Required: PyTorch.
    """
    result = analyze_jd(text)
    
    all_skills = [s.lower() for s in result.required_skills + result.preferred_skills]
    assert "docker" not in all_skills
    assert "kubernetes" not in all_skills
    assert "cuda" not in all_skills
    assert "tensorrt" not in all_skills

def test_no_preferred_skills():
    # Covers: 10 (No preferred skills)
    text = "We need a Python developer. Required: Python, SQL. That is all."
    result = analyze_jd(text)
    
    assert "Python" in result.required_skills
    assert len(result.preferred_skills) == 0

def test_certifications():
    # Covers: 12 (Certifications)
    text = "Need someone with AWS Certified Solutions Architect."
    result = analyze_jd(text)
    
    assert any("AWS" in c for c in result.certifications) or any("AWS" in c for c in result.qualifications)

def test_malformed_ai_output_retry():
    # Covers: 14 (Validation) and 15 (Invalid AI output handling)
    from src.services.ai import call_ai
    
    # We will mock the OpenAI client to return bad JSON first, then good JSON
    bad_json = '{"job_title": "Test", "experience_min_years": "Two"}' # string instead of float
    good_json = '{"job_title": "Test", "experience_min_years": 2}'
    
    with patch("src.services.ai.get_client") as mock_get_client:
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        
        # Setup side_effect to return bad, then good
        mock_choice_bad = MagicMock()
        mock_choice_bad.message.content = bad_json
        
        mock_choice_good = MagicMock()
        mock_choice_good.message.content = good_json
        
        mock_response_bad = MagicMock()
        mock_response_bad.choices = [mock_choice_bad]
        
        mock_response_good = MagicMock()
        mock_response_good.choices = [mock_choice_good]
        
        mock_client.chat.completions.create.side_effect = [
            mock_response_bad,
            mock_response_good
        ]
        
        # Act
        result = call_ai("system", "user", JobAnalysis, max_retries=1)
        
        # Assert
        assert result.experience_min_years == 2
        assert mock_client.chat.completions.create.call_count == 2
        
def test_malformed_ai_output_failure():
    # If it fails twice, it should raise ValidationError
    bad_json = '{"experience_min_years": "Two"}'
    
    with patch("src.services.ai.get_client") as mock_get_client:
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        
        mock_choice_bad = MagicMock()
        mock_choice_bad.message.content = bad_json
        
        mock_response_bad = MagicMock()
        mock_response_bad.choices = [mock_choice_bad]
        
        mock_client.chat.completions.create.return_value = mock_response_bad
        
        with pytest.raises(ValidationError):
            call_ai("system", "user", JobAnalysis, max_retries=1)


def test_empty_or_whitespace_jd_returns_fallback():
    from src.services.jd_analyzer import analyze_jd
    # Empty string, None, and whitespace-only JDs should not call the LLM and should return a clean default
    for empty_input in ["", "   \n\t  ", None]:
        res = analyze_jd(empty_input)
        assert res.job_title == "Unknown"
        assert res.required_skills == []


def test_clean_jd_text_sanitization():
    from src.services.jd_analyzer import clean_jd_text
    html_raw = "<div><p>Software Engineer</p><br><ul><li>Python &amp; SQL</li><li>Docker</li></ul></div>"
    cleaned = clean_jd_text(html_raw)
    assert "<" not in cleaned
    assert ">" not in cleaned
    assert "Python & SQL" in cleaned
    assert "• Docker" in cleaned

