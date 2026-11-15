import pytest
import os
from unittest.mock import patch, MagicMock
from src.services.pipeline.latex import find_latex_compiler, compile_latex_to_pdf
from src.services.tailoring.tailor import ResumeTailor
from src.schemas.jd import JobAnalysis
from src.schemas.matching import UserProfile
from src.schemas.project import ProjectDraft

def test_find_latex_compiler():
    """Verify that tectonic or another valid compiler is discovered."""
    compiler_path, compiler_type = find_latex_compiler()
    assert compiler_path is not None
    assert os.path.exists(compiler_path)
    assert compiler_type in ["tectonic", "pdflatex", "xelatex"]

def test_compile_valid_latex():
    """Verify that valid LaTeX compiles to a real PDF file."""
    valid_latex = r"""\documentclass{article}
\begin{document}
\title{JobSPY Test Resume}
\author{Test Candidate}
\maketitle
\section*{Experience}
Senior Software Engineer with expertise in Python and Distributed Systems.
\end{document}
"""
    success, tex_path, pdf_path, error_message = compile_latex_to_pdf(valid_latex, job_id=99999)
    assert success is True
    assert error_message is None
    assert tex_path is not None
    assert os.path.exists(tex_path)
    assert pdf_path is not None
    assert os.path.exists(pdf_path)
    assert pdf_path.endswith(".pdf")
    assert os.path.getsize(pdf_path) > 0

def test_compile_invalid_latex():
    """Verify that invalid LaTeX fails gracefully without raising an unhandled exception."""
    invalid_latex = r"""\documentclass{article}
\begin{document}
\undefinedmacro{this should fail}
"""
    success, tex_path, pdf_path, error_message = compile_latex_to_pdf(invalid_latex, job_id=99998)
    assert success is False
    assert pdf_path is None
    assert tex_path is not None
    assert os.path.exists(tex_path)
    assert error_message is not None
    assert "error" in error_message.lower() or "undefined" in error_message.lower()

@patch("src.services.tailoring.llm_tailor.call_ai_text")
def test_tailor_resume_latex_with_none_match_result(mock_call_ai_text):
    """Verify tailor_resume_latex handles match_result=None without AttributeError."""
    mock_call_ai_text.return_value = r"\documentclass{article}\begin{document}Tailored Resume\end{document}"
    
    tailor = ResumeTailor()
    job = JobAnalysis(job_title="Backend Engineer", required_skills=["Python", "FastAPI"])
    user = UserProfile(target_roles=["Backend Engineer"], skills=["Python", "FastAPI"])
    projects = [
        ProjectDraft(
            name="Proj1",
            problem_statement="Problem",
            solution="Solution",
            procedure="Implementation steps",
            results="Achieved 99.9% uptime",
            tech_stack=["Python", "FastAPI"]
        )
    ]
    template_content = r"\documentclass{article}\begin{document}TEMPLATE\end{document}"

    latex = tailor.tailor_resume_latex(
        job=job,
        user=user,
        match_result=None,  # Crucial test for NoneType bug
        top_projects=projects,
        template_latex=template_content
    )

    assert r"\documentclass{article}" in latex
    assert mock_call_ai_text.called

def test_template_api_crud():
    from fastapi.testclient import TestClient
    from src.api.main import app
    client = TestClient(app)

    # 1. List templates
    resp = client.get("/api/templates/")
    assert resp.status_code == 200
    templates = resp.json()
    assert isinstance(templates, list)
    assert len(templates) >= 1

    # 2. Create a new template
    new_template_payload = {
        "name": "Test Modern Template",
        "description": "A test LaTeX template",
        "content": r"\documentclass{article}\begin{document}Hello World\end{document}",
        "is_default": False
    }
    create_resp = client.post("/api/templates/", json=new_template_payload)
    assert create_resp.status_code == 200
    created = create_resp.json()
    assert created["name"] == "Test Modern Template"
    template_id = created["id"]

    # 3. Update template
    update_resp = client.put(f"/api/templates/{template_id}", json={"content": r"\documentclass{article}\begin{document}Updated\end{document}"})
    assert update_resp.status_code == 200
    assert "Updated" in update_resp.json()["content"]

    # 4. Set as default
    set_default_resp = client.post(f"/api/templates/{template_id}/set-default")
    assert set_default_resp.status_code == 200
    assert set_default_resp.json()["is_default"] is True

    # 5. Delete template
    del_resp = client.delete(f"/api/templates/{template_id}")
    assert del_resp.status_code == 200

def test_latex_resume_endpoints():
    from fastapi.testclient import TestClient
    from src.api.main import app
    from src.database.session import get_db
    from src.database.models import Job, TailoredResumeRecord
    from datetime import datetime
    client = TestClient(app)

    db = next(get_db())
    test_job = Job(
        title="Test LaTeX Engineer",
        company="LaTeX Corp",
        complete_jd="We are looking for a Senior Software Engineer with Python experience.",
        created_at=datetime.utcnow(),
        status="READY"
    )
    db.add(test_job)
    db.commit()
    db.refresh(test_job)

    try:
        # 1. Initially no latex source
        resp = client.get(f"/api/jobs/{test_job.id}/resume/latex")
        assert resp.status_code == 200
        assert resp.json()["latex_source"] == ""

        # 2. Save edited latex source & compile
        valid_latex = r"""\documentclass{article}
\begin{document}
\title{Candidate Resume}
\author{Jane Doe}
\maketitle
\section*{Summary}
Experienced Cloud Engineer.
\end{document}"""
        put_resp = client.put(f"/api/jobs/{test_job.id}/resume/latex", json={"latex_source": valid_latex})
        assert put_resp.status_code == 200
        data = put_resp.json()
        assert data["success"] is True

        # 3. Get updated latex source
        get_resp = client.get(f"/api/jobs/{test_job.id}/resume/latex")
        assert get_resp.status_code == 200
        assert "Experienced Cloud Engineer" in get_resp.json()["latex_source"]

        # 4. Recompile on demand
        compile_resp = client.post(f"/api/jobs/{test_job.id}/resume/compile")
        assert compile_resp.status_code == 200
        assert compile_resp.json()["success"] is True

        # 5. Download / view PDF
        pdf_resp = client.get(f"/api/jobs/{test_job.id}/resume/pdf")
        assert pdf_resp.status_code == 200
        assert pdf_resp.headers["content-type"] == "application/pdf"
        assert len(pdf_resp.content) > 0

        # 6. Download TeX
        tex_resp = client.get(f"/api/jobs/{test_job.id}/resume/tex")
        assert tex_resp.status_code == 200
        assert b"Experienced Cloud Engineer" in tex_resp.content

        # 7. Fact check the LaTeX resume
        fc_resp = client.post(f"/api/jobs/{test_job.id}/fact-check")
        assert fc_resp.status_code == 200
        assert fc_resp.json()["status"] in ["PASS", "REVIEW", "FAIL"]

    finally:
        db.delete(test_job)
        db.commit()

