import pytest
from unittest.mock import patch, MagicMock
from src.services.discovery.base import RawJob
from src.services.discovery.service import JobDiscoveryService
from src.schemas.matching import UserProfile

@pytest.fixture
def mock_ats_source():
    with patch("src.services.discovery.service.DirectATSSource") as MockSource:
        mock_instance = MockSource.return_value
        
        # Return a mix of jobs
        mock_instance.fetch_jobs.return_value = [
            RawJob(id="1", title="Machine Learning Engineer", company_name="Stripe", location="Remote", description="...", url="http://x.com/1", remote=True, source="Direct_Greenhouse"),
            RawJob(id="2", title="Frontend Developer", company_name="Airbnb", location="San Francisco, CA", description="...", url="http://x.com/2", remote=False, source="Direct_Greenhouse"),
            RawJob(id="3", title="Data Scientist", company_name="Netflix", location="Los Gatos, CA", description="...", url="http://x.com/3", remote=False, source="Direct_Lever"),
            RawJob(id="4", title="Senior AI Researcher", company_name="Anthropic", location="Remote US", description="...", url="http://x.com/4", remote=True, source="Direct_Lever")
        ]
        yield mock_instance

def test_discovery_filtering(mock_ats_source):
    # Setup mock db session
    mock_db = MagicMock()
    
    # Mock upsert_job to return a fake job and True for created
    with patch("src.database.repositories.job_repository.JobRepository.upsert_job") as mock_upsert:
        mock_job = MagicMock()
        mock_job.id = 99
        mock_job.title = "Mock Title"
        mock_job.company = "Mock Company"
        mock_job.location = "Remote"
        mock_job.source = "Mock Source"
        mock_upsert.return_value = (mock_job, True)
        
        service = JobDiscoveryService()
        
        # Test 1: Filter by role
        profile = UserProfile(target_roles=["Data Scientist"], experience_years=2, remote_preference="")
        result = service.discover_jobs(mock_db, profile)
        
        assert result["fetched"] == 4
        # Should only match Data Scientist
        assert result["new_jobs"] + result["updated_jobs"] == 1
        
        # Test 2: Filter by remote preference only (with senior-qualified candidate)
        profile2 = UserProfile(target_roles=[], experience_years=5, remote_preference="remote")
        result2 = service.discover_jobs(mock_db, profile2)
        
        assert result2["fetched"] == 4
        # Matches ML Engineer and Senior AI Researcher (remote=True, candidate qualified)
        assert result2["new_jobs"] + result2["updated_jobs"] == 2

        # Test 2b: Junior candidate with remote pref excludes senior role
        profile2_junior = UserProfile(target_roles=[], experience_years=1, remote_preference="remote")
        result2_junior = service.discover_jobs(mock_db, profile2_junior)
        # Matches ML Engineer only (Senior AI Researcher rejected by Seniority Gate)
        assert result2_junior["new_jobs"] + result2_junior["updated_jobs"] == 1
        
        # Test 3: Location filter
        profile3 = UserProfile(target_roles=["Developer"], locations=["San Francisco"], experience_years=2, remote_preference="")
        result3 = service.discover_jobs(mock_db, profile3)
        assert result3["new_jobs"] + result3["updated_jobs"] == 1  # Frontend Developer


def test_is_location_or_remote_match_country_agnostic():
    from src.services.discovery.service import is_location_or_remote_match
    from src.services.discovery.base import RawJob

    def make_job(title="Software Engineer", location="", remote=False):
        return RawJob(
            id="test:1",
            title=title,
            company_name="Acme",
            location=location,
            description="...",
            url="http://x.com",
            remote=remote,
            source="test"
        )

    # ── 1. GERMANY USER ──────────────────────────────────────────
    # Country-level preference: Germany
    de_user_locs = ["Germany"]
    
    # Allows relevant onsite jobs across Germany
    assert is_location_or_remote_match(make_job(location="Berlin, Germany", remote=False), de_user_locs, "onsite") is True
    assert is_location_or_remote_match(make_job(location="Munich, Bavaria", remote=False), de_user_locs, "onsite") is True
    assert is_location_or_remote_match(make_job(location="Frankfurt", remote=False), de_user_locs, "onsite") is True
    
    # Rejects clearly irrelevant foreign onsite jobs
    assert is_location_or_remote_match(make_job(location="London, United Kingdom", remote=False), de_user_locs, "onsite") is False
    assert is_location_or_remote_match(make_job(location="San Francisco, CA", remote=False), de_user_locs, "onsite") is False
    assert is_location_or_remote_match(make_job(location="Bengaluru, India", remote=False), de_user_locs, "onsite") is False

    # Disqualifies remote jobs restricted to foreign jurisdictions (e.g. Remote US, Remote UK for Germany candidate)
    assert is_location_or_remote_match(make_job(location="Remote - US", remote=True), de_user_locs, "remote") is False
    assert is_location_or_remote_match(make_job(location="Home based - Worldwide", remote=True), de_user_locs, "remote") is True
    assert is_location_or_remote_match(make_job(location="Remote UK", remote=True), de_user_locs, "remote") is False

    # ── 2. UK USER ───────────────────────────────────────────────
    # City preference: London
    uk_user_locs = ["London"]
    assert is_location_or_remote_match(make_job(location="London", remote=False), uk_user_locs, "onsite") is True
    # Allows secondary city in same country
    assert is_location_or_remote_match(make_job(location="Manchester, UK", remote=False), uk_user_locs, "onsite") is True
    # Rejects foreign onsite
    assert is_location_or_remote_match(make_job(location="Berlin, Germany", remote=False), uk_user_locs, "onsite") is False
    assert is_location_or_remote_match(make_job(location="San Francisco, CA", remote=False), uk_user_locs, "onsite") is False

    # ── 3. INDIA USER ────────────────────────────────────────────
    in_user_locs = ["India", "Hyderabad"]
    assert is_location_or_remote_match(make_job(location="Hyderabad, Telangana", remote=False), in_user_locs, "any") is True
    assert is_location_or_remote_match(make_job(location="Bengaluru, Karnataka, India", remote=False), in_user_locs, "any") is True
    assert is_location_or_remote_match(make_job(location="Pune", remote=False), in_user_locs, "any") is True
    # Rejects US/UK-only onsite jobs
    assert is_location_or_remote_match(make_job(location="London, United Kingdom", remote=False), in_user_locs, "any") is False
    assert is_location_or_remote_match(make_job(location="New York, NY (HQ)", remote=False), in_user_locs, "any") is False
    assert is_location_or_remote_match(make_job(location="San Francisco, CA", remote=False), in_user_locs, "any") is False

    # Disqualifies foreign remote jobs (US/Canada only), allows domestic India and Worldwide
    assert is_location_or_remote_match(make_job(location="Remote - India", remote=True), in_user_locs, "remote") is True
    assert is_location_or_remote_match(make_job(location="Remote - United States", remote=True), in_user_locs, "remote") is False
    assert is_location_or_remote_match(make_job(location="Remote Canada", remote=True), in_user_locs, "remote") is False

    # ── 4. CITY SYNONYMS ─────────────────────────────────────────
    assert is_location_or_remote_match(make_job(location="Bengaluru", remote=False), ["Bangalore"], "onsite") is True
    assert is_location_or_remote_match(make_job(location="Bangalore", remote=False), ["Bengaluru"], "onsite") is True
    assert is_location_or_remote_match(make_job(location="München", remote=False), ["Munich"], "onsite") is True
    assert is_location_or_remote_match(make_job(location="Köln", remote=False), ["Cologne"], "onsite") is True

    # ── 5. AMBIGUOUS LOCATIONS PRESERVED ─────────────────────────
    assert is_location_or_remote_match(make_job(location="", remote=False), de_user_locs, "any") is True
    assert is_location_or_remote_match(make_job(location=None, remote=False), in_user_locs, "remote") is True
    assert is_location_or_remote_match(make_job(location="Multiple Locations", remote=False), uk_user_locs, "any") is True
    assert is_location_or_remote_match(make_job(location="Worldwide", remote=False), in_user_locs, "any") is True
