import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database.models import Base, Project, Job, UserProfile, JobAnalysisRecord
from src.database.repositories.profile_repository import ProfileRepository
from src.database.repositories.job_repository import JobRepository
from src.services.project import ProjectService
from src.schemas.matching import UserProfile as UserProfileSchema
from src.schemas.project import ProjectDraft
from src.schemas.jd import JobAnalysis
from src.schemas.matching import MatchResult
from src.schemas.selection import ProjectRelevanceResult
from src.schemas.tailoring import TailoringResult, TailoredResumeContent, TailoredSummary, ATSOptimizationResult
from src.schemas.validation import FactCheckResult, ValidationStatus

# Use an in-memory SQLite DB for tests
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="function")
def db():
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    yield session
    session.close()
    Base.metadata.drop_all(bind=engine)

def test_user_profile_persistence(db):
    profile = ProfileRepository.get_profile(db)
    assert profile.id == 1
    assert profile.target_roles == []
    
    update_data = UserProfileSchema(
        target_roles=["Engineer"],
        experience_years=5.5,
        locations=["Remote"],
        remote_preference="yes",
        skills=["Python"]
    )
    
    updated = ProfileRepository.update_profile(db, update_data)
    assert updated.experience_years == 5.5
    assert updated.target_roles == ["Engineer"]

def test_project_persistence(db):
    draft = ProjectDraft(
        name="DB Project",
        problem_statement="PS",
        solution="Sol",
        tech_stack=["Python"],
        procedure="Proc",
        results="Res"
    )
    
    project = ProjectService.create_project(db, draft)
    assert project.id is not None
    assert project.name == "DB Project"
    
    projects = ProjectService.list_projects(db)
    assert len(projects) == 1

def test_realistic_job_workflow(db):
    # 1. Create Job with Complete JD
    job = JobRepository.create_job(
        db, 
        title="ML Engineer", 
        company="Example AI Company", 
        complete_jd="We are looking for an ML Engineer in Bangalore to build AI models.",
        location="Bangalore",
        application_url="https://example.com/apply"
    )
    assert job.id is not None
    assert job.status == "NEW"
    
    # 2. Store JD Analysis
    analysis = JobAnalysis(
        job_title="ML Engineer",
        company_name="Example AI Company",
        location="Bangalore",
        required_skills=["Python", "ML"]
    )
    JobRepository.save_analysis(db, job.id, analysis)
    
    # 3. Store Match Result
    match = MatchResult(
        overall_match_score=94.5,
        deterministic_score=90.0,
        role_fit=90, skill_match=90, experience_fit=90, location_fit=90, preference_fit=90,
        recommendation="Strong Match",
        explanation="Great",
        confidence="High"
    )
    JobRepository.save_match_result(db, job.id, match)
    
    # 4. Store Project Selection
    selection = [
        ProjectRelevanceResult(
            project_name="AI Project",
            final_relevance_score=95.0,
            deterministic_score=95.0,
            skill_relevance=90, technology_relevance=90, responsibility_relevance=90,
            domain_relevance=90, problem_solution_relevance=90, methodology_relevance=90,
            evidence_strength="Strong",
            explanation="Very relevant",
            confidence="High",
            recommendation="Include"
        )
    ]
    JobRepository.save_project_selection(db, job.id, selection)
    
    # 5. Store Tailored Resume
    tailoring = TailoringResult(
        resume_content=TailoredResumeContent(
            summary=TailoredSummary(text="I am an ML engineer", source_facts=[]),
            skills={}, experience=[], projects=[], education=[], certifications=[], coursework=[], achievements=[], other_sections={}
        ),
        ats_analysis=ATSOptimizationResult(
            important_jd_terms=[], supported_terms=[], supported_terms_used=[],
            supported_terms_not_used=[], unsupported_terms_excluded=[], required_terms_missing=[],
            preferred_terms_missing=[], unsupported_claims_detected=[], required_skill_coverage=100.0,
            preferred_skill_coverage=100.0, keyword_overuse_flags=[], structural_flags=[]
        )
    )
    resume = JobRepository.save_tailored_resume(db, job.id, tailoring)
    
    # 6. Store Fact Check
    fact_check = FactCheckResult(
        status=ValidationStatus.PASS,
        checked_items=1, issues=[], unsupported_technologies=[], unsupported_numbers=[],
        unsupported_experience=[], unsupported_certifications=[], unsupported_project_claims=[],
        uncertain_claims=[], recommendation="Looks good"
    )
    JobRepository.save_fact_check(db, resume.id, fact_check)
    
    # 7. Update Application
    app = JobRepository.update_application_status(db, job.id, "APPLIED", notes="Sent email")
    assert app.status == "APPLIED"
    
    # 8. Retrieve complete job and verify relationships
    retrieved_job = JobRepository.get_job(db, job.id)
    assert retrieved_job.company == "Example AI Company"
    assert retrieved_job.complete_jd.startswith("We are looking")
    assert retrieved_job.match_score == 94.5
    assert retrieved_job.status == "TAILORED"
    
    assert retrieved_job.analysis is not None
    assert retrieved_job.analysis.analysis_json["required_skills"] == ["Python", "ML"]
    
    assert retrieved_job.match_result is not None
    assert retrieved_job.match_result.score == 94.5
    
    assert retrieved_job.project_selection is not None
    assert len(retrieved_job.project_selection.selection_json) == 1
    
    assert len(retrieved_job.tailored_resumes) == 1
    assert retrieved_job.tailored_resumes[0].resume_json["summary"]["text"] == "I am an ML engineer"
    
    assert retrieved_job.tailored_resumes[0].fact_check is not None
    assert retrieved_job.tailored_resumes[0].fact_check.status == "PASS"
    
    assert retrieved_job.application is not None
    assert retrieved_job.application.status == "APPLIED"

def test_delete_cascade(db):
    job = JobRepository.create_job(db, title="ML", company="C", complete_jd="JD")
    JobRepository.save_analysis(db, job.id, JobAnalysis(job_title="ML", company_name="C"))
    
    # Verify records exist
    assert db.query(Job).count() == 1
    assert db.query(JobAnalysisRecord).count() == 1
    
    # Delete job
    db.delete(job)
    db.commit()
    
    # Verify cascade
    assert db.query(Job).count() == 0
    assert db.query(JobAnalysisRecord).count() == 0


def test_rerun_idempotency(db):
    # Tests that re-running analysis, match, and project selection for the same job does not crash with UNIQUE constraint errors
    from src.database.models import ProjectSelectionRecord, MatchResultRecord
    job = JobRepository.create_job(db, title="Software Engineer", company="Acme", complete_jd="Looking for SWE")
    
    # Run 1
    analysis1 = JobAnalysis(job_title="Software Engineer", company_name="Acme", required_skills=["Python"])
    JobRepository.save_analysis(db, job.id, analysis1)
    
    match1 = MatchResult(
        overall_match_score=80.0, deterministic_score=80.0,
        role_fit=80, skill_match=80, experience_fit=80, location_fit=80, preference_fit=80,
        recommendation="Good", explanation="Good fit", confidence="Medium"
    )
    JobRepository.save_match_result(db, job.id, match1)
    
    sel1 = [ProjectRelevanceResult(
        project_name="Proj 1", final_relevance_score=85.0, deterministic_score=85.0,
        skill_relevance=80, technology_relevance=80, responsibility_relevance=80,
        domain_relevance=80, problem_solution_relevance=80, methodology_relevance=80,
        evidence_strength="Strong", explanation="Rel", confidence="High", recommendation="Include"
    )]
    JobRepository.save_project_selection(db, job.id, sel1)
    
    # Run 2 (Rerun on the same job)
    analysis2 = JobAnalysis(job_title="Senior Software Engineer", company_name="Acme", required_skills=["Python", "Go"])
    JobRepository.save_analysis(db, job.id, analysis2)
    
    match2 = MatchResult(
        overall_match_score=90.0, deterministic_score=90.0,
        role_fit=90, skill_match=90, experience_fit=90, location_fit=90, preference_fit=90,
        recommendation="Strong Match", explanation="Updated fit", confidence="High"
    )
    JobRepository.save_match_result(db, job.id, match2)
    
    sel2 = [ProjectRelevanceResult(
        project_name="Proj 2", final_relevance_score=95.0, deterministic_score=95.0,
        skill_relevance=90, technology_relevance=90, responsibility_relevance=90,
        domain_relevance=90, problem_solution_relevance=90, methodology_relevance=90,
        evidence_strength="Strong", explanation="Updated Rel", confidence="High", recommendation="Include"
    )]
    JobRepository.save_project_selection(db, job.id, sel2)
    
    # Assert single records with updated values, no constraint errors
    assert db.query(JobAnalysisRecord).filter(JobAnalysisRecord.job_id == job.id).count() == 1
    assert db.query(MatchResultRecord).filter(MatchResultRecord.job_id == job.id).count() == 1
    assert db.query(ProjectSelectionRecord).filter(ProjectSelectionRecord.job_id == job.id).count() == 1
    
    sel_rec = db.query(ProjectSelectionRecord).filter(ProjectSelectionRecord.job_id == job.id).first()
    assert sel_rec.selection_json[0]["project_name"] == "Proj 2"

