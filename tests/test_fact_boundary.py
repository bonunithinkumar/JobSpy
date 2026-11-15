import pytest
from unittest.mock import patch
from src.services.extraction import extract_projects_from_resume
from src.schemas.project import ProjectDraftList, ProjectDraft

@patch("src.services.extraction.call_ai")
def test_fact_boundary_prompt(mock_call_ai):
    mock_call_ai.return_value = ProjectDraftList(
        projects=[
            ProjectDraft(
                name="Test",
                problem_statement="Test",
                solution="Test",
                tech_stack=["Python"],
                procedure="Test",
                results="Test"
            )
        ]
    )
    
    extract_projects_from_resume("Test resume text")
    
    assert mock_call_ai.called
    args, kwargs = mock_call_ai.call_args
    system_prompt = args[0]
    
    assert "FACT BOUNDARY" in system_prompt
    assert "Do NOT invent, infer, embellish" in system_prompt
    assert "Extract ONLY information explicitly stated" in system_prompt
