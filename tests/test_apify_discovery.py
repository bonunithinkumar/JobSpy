import pytest
from unittest.mock import patch, MagicMock
from src.schemas.matching import UserProfile
from src.services.discovery.apify_actors.fantastic_jobs import FantasticJobsSource
from src.services.discovery.apify_actors.naukri import NaukriSource
from src.services.discovery.apify_actors.linkedin import LinkedInSource
from src.services.discovery.apify_actors.internshala import InternshalaSource
from src.services.discovery.direct_ats import DirectATSSource
from src.services.discovery.service import JobDiscoveryService
from src.database.models import Base, Job
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

@pytest.fixture
def test_db():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()
    Base.metadata.drop_all(bind=engine)

@pytest.fixture
def mock_profile():
    return UserProfile(
        target_roles=["Software Engineer", "Machine Learning Engineer"],
        locations=["Bengaluru", "India"],
        remote_preference="remote",
        experience_years=1.0,
        experience_level="fresher",
        skills=["Python", "FastAPI", "PyTorch"],
        tracked_companies=[{"provider": "greenhouse", "company": "stripe"}]
    )

# 1. Fantastic Jobs Actor Tests
def test_fantastic_jobs_build_input(mock_profile):
    source = FantasticJobsSource(profile=mock_profile, token="test_token")
    payload = source.build_input()
    assert "Software Engineer" in payload["titleSearch"]
    assert "Bengaluru" in payload["locationSearch"]
    assert payload["timeRange"] == "7d"
    assert payload["maxJobs"] >= 30

def test_fantastic_jobs_normalization(mock_profile):
    source = FantasticJobsSource(profile=mock_profile, token="test_token")
    raw_item = {
        "id": "fj_123",
        "title": "Software Engineer, Core Backend",
        "organization": "Acme Corp",
        "locations_derived": ["Bengaluru, Karnataka, India"],
        "url": "https://careers.acme.com/jobs/123",
        "description_text": "Join our backend team building high-performance microservices.",
        "ai_work_arrangement": "Remote",
        "date_posted": "2026-10-22T10:00:00Z"
    }
    job = source.normalize_item(raw_item)
    assert job is not None
    assert job.id == "fantastic:fj_123"
    assert job.title == "Software Engineer, Core Backend"
    assert job.company_name == "Acme Corp"
    assert job.location == "Bengaluru, Karnataka, India"
    assert job.remote is True
    assert job.source == "Apify_FantasticJobs"

# 2. Naukri Actor Tests
def test_naukri_build_input(mock_profile):
    source = NaukriSource(profile=mock_profile, token="test_token")
    payload = source.build_input()
    assert "software engineer" in payload["keyword"]
    assert payload["location"] == "Bengaluru"
    assert payload["experience"] == "0"
    assert payload["maxJobs"] >= 50
    assert payload["fetchDetails"] is True

def test_naukri_normalization(mock_profile):
    source = NaukriSource(profile=mock_profile, token="test_token")
    raw_item = {
        "jobDetails": {
            "jobId": "987654321",
            "title": "Python Developer - Intern / Fresher",
            "companyDetail": {"name": "Infosys"},
            "locations": [{"label": "Bengaluru"}],
            "staticUrl": "https://www.naukri.com/job-listings-987654321",
            "description": "Looking for entry level Python developers.",
            "wfhType": "Remote"
        }
    }
    job = source.normalize_item(raw_item)
    assert job is not None
    assert job.id == "naukri:987654321"
    assert job.title == "Python Developer - Intern / Fresher"
    assert job.company_name == "Infosys"
    assert job.location == "Bengaluru"
    assert job.remote is True
    assert job.source == "Apify_Naukri"

# 3. LinkedIn Actor Tests
def test_linkedin_build_input(mock_profile):
    source = LinkedInSource(profile=mock_profile, token="test_token")
    payload = source.build_input()
    assert "Software Engineer" in payload["titles"]
    assert "Bengaluru" in payload["locations"]
    assert payload["experienceLevels"] == ["1", "2"]
    assert payload["rows"] >= 25

def test_linkedin_normalization(mock_profile):
    source = LinkedInSource(profile=mock_profile, token="test_token")
    raw_item = {
        "id": "li_45678",
        "title": "Junior AI / ML Engineer",
        "companyName": "Google",
        "location": "Bangalore, India",
        "jobUrl": "https://www.linkedin.com/jobs/view/45678",
        "description": "Work on Gemini and PyTorch models.",
        "workType": "remote",
        "publishedAt": "2026-10-21"
    }
    job = source.normalize_item(raw_item)
    assert job is not None
    assert job.id == "linkedin:li_45678"
    assert job.title == "Junior AI / ML Engineer"
    assert job.company_name == "Google"
    assert job.remote is True
    assert job.source == "Apify_LinkedIn"

# 4. Internshala Actor Tests
def test_internshala_build_input(mock_profile):
    source = InternshalaSource(profile=mock_profile, token="test_token")
    payload = source.build_input()
    assert any("Software Engineer" in k or "Machine Learning" in k for k in payload["searchKeywords"])
    assert payload["employmentType"] == "internship"
    assert payload["workFromHome"] is True
    assert payload["maxResults"] >= 25

def test_internshala_normalization(mock_profile):
    source = InternshalaSource(profile=mock_profile, token="test_token")
    raw_item = {
        "listing_id": "ish_123",
        "title": "Backend Engineering Intern",
        "company": "Swiggy",
        "location": "Bangalore",
        "apply_url": "https://internshala.com/internship/detail/backend-intern-123",
        "description": "3 month internship working with Python and FastAPI.",
        "work_from_home": True,
        "skills": ["Python", "FastAPI"]
    }
    job = source.normalize_item(raw_item)
    assert job is not None
    assert job.id.startswith("internshala:")
    assert job.title == "Backend Engineering Intern"
    assert job.company_name == "Swiggy"
    assert job.remote is True
    assert job.source == "Apify_Internshala"
    assert "Required Skills: Python, FastAPI" in job.description

# 5. Missing Token and Error Resilience
def test_missing_token_safe_noop(mock_profile):
    with patch.dict("os.environ", {}, clear=True):
        source = FantasticJobsSource(profile=mock_profile, token="")
        assert source.is_configured() is False
        jobs = source.fetch_jobs()
        assert jobs == []

def test_actor_timeout_graceful_catch(mock_profile):
    source = NaukriSource(profile=mock_profile, token="dummy_token")
    with patch.object(source, "run_actor_and_fetch_items", side_effect=TimeoutError("Apify run timed out")):
        jobs = source.fetch_jobs()
        assert jobs == []

# 6. DirectATSSource with SmartRecruiters and Workable
def test_direct_ats_expanded_providers():
    source = DirectATSSource()
    providers = {c["provider"] for c in source.companies}
    assert "greenhouse" in providers
    assert "lever" in providers
    assert "ashby" in providers
    assert "smartrecruiters" in providers
    assert "workable" in providers

# 7. JobDiscoveryService Hybrid Adapter Dispatch
def test_discovery_service_adapter_selection(mock_profile, test_db):
    svc = JobDiscoveryService()

    # Mock the Direct ATS fetch
    fake_raw_job = MagicMock()
    fake_raw_job.id = "greenhouse:1234"
    fake_raw_job.title = "Software Engineer"
    fake_raw_job.company_name = "Stripe"
    fake_raw_job.location = "Bengaluru, India"
    fake_raw_job.description = "Core payment platform engineer"
    fake_raw_job.url = "https://boards.greenhouse.io/stripe/jobs/1234"
    fake_raw_job.remote = True
    fake_raw_job.source = "Direct_Greenhouse"
    fake_raw_job.posted_at = None

    with patch.object(DirectATSSource, "fetch_jobs", return_value=[fake_raw_job]):
        mock_profile.enabled_adapters = ["direct_ats"]
        res = svc.discover_jobs(test_db, mock_profile)
        assert res["source"] == "direct_ats"
        assert res["fetched"] == 1
        assert res["new_jobs"] == 1

        # Check job persisted in DB
        db_job = test_db.query(Job).filter(Job.source == "Direct_Greenhouse").first()
        assert db_job is not None
        assert db_job.title == "Software Engineer"
        assert db_job.company == "Stripe"
