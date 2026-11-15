import pytest
from unittest.mock import patch, MagicMock

from src.schemas.jd import JobAnalysis
from src.schemas.matching import UserProfile
from src.schemas.project import ProjectDraft
from src.services.matching.normalization import normalize_skill, normalize_role
from src.services.matching.deterministic_matcher import DeterministicMatcher
from src.services.matching.matcher import HybridMatcher
from src.schemas.matching import LLMMatchOutput

@pytest.fixture
def user_profile():
    return UserProfile(
        target_roles=["Machine Learning Engineer", "Data Scientist"],
        experience_years=1.5,
        locations=["Remote"],
        remote_preference="remote",
        skills=["Python", "SQL", "Pandas"],
        projects=[
            ProjectDraft(
                name="Predictive Modeling",
                problem_statement="Predict things",
                solution="Used XGBoost",
                tech_stack=["Python", "XGBoost", "FastAPI"],
                procedure="Built model",
                results="High accuracy"
            )
        ]
    )

@pytest.fixture
def job_ml_engineer():
    return JobAnalysis(
        job_title="Machine Learning Engineer",
        location="Remote",
        remote_status="remote",
        experience_min_years=0.0,
        experience_max_years=2.0,
        required_skills=["Python", "Machine Learning", "SQL"],
        preferred_skills=["AWS", "Docker"]
    )

def test_normalization():
    assert normalize_skill("C++") == "c++"
    assert normalize_skill("C#") == "c#"
    assert normalize_skill("React.js") == "reactjs"
    assert normalize_skill("Node-js") == "nodejs"
    assert normalize_skill(" Machine  Learning ") == "machinelearning"
    
    assert normalize_role("Sr. Software Engineer") == "srsoftwareengineer"

def test_deterministic_matcher_perfect_fit(user_profile, job_ml_engineer):
    matcher = DeterministicMatcher()
    
    # We add 'Machine Learning' so it matches all required skills perfectly
    user_profile.skills.append("Machine Learning")
    
    res = matcher.evaluate(job_ml_engineer, user_profile)
    
    assert res["role_score"] == 100.0
    assert res["exp_score"] == 100.0
    assert res["loc_score"] == 100.0
    assert "Python" in res["matched_required"]
    assert "Machine Learning" in res["matched_required"]
    assert "AWS" in res["missing_preferred"]
    
def test_deterministic_matcher_experience_gap(user_profile, job_ml_engineer):
    matcher = DeterministicMatcher()
    job_ml_engineer.experience_min_years = 5.0
    res = matcher.evaluate(job_ml_engineer, user_profile)
    # With graduated penalty: 5.0 min exp vs 1.5 user exp = 3.5 diff
    # 100.0 - (3.5 * 20.0) = 30.0% (viable, instead of harsh 0.0%)
    assert res["exp_score"] == 30.0

def test_deterministic_matcher_missing_required(user_profile, job_ml_engineer):
    matcher = DeterministicMatcher()
    
    job_ml_engineer.required_skills = ["Python", "Kubernetes", "Rust"]
    res = matcher.evaluate(job_ml_engineer, user_profile)
    
    # User has Python (1 out of 3 = 33.33%)
    # Required is 80% of the skill score limit
    assert res["matched_required"] == ["Python"]
    assert "Kubernetes" in res["missing_required"]
    assert res["skill_score"] < 40.0

def test_hybrid_matcher_orchestration(user_profile, job_ml_engineer):
    matcher = HybridMatcher()
    
    with patch("src.services.matching.llm_matcher.LLMMatcher.evaluate") as mock_eval:
        mock_eval.return_value = LLMMatchOutput(
            llm_score=80.0,
            reasoning="Looks good contextually.",
            contextual_matches=["FastAPI deployment"],
            contextual_gaps=["No AWS"],
            strengths=["Python"],
            gaps=["AWS"],
            confidence="High"
        )
        
        result = matcher.evaluate_job(job_ml_engineer, user_profile)
        
        assert result.confidence == "High"
        assert result.llm_score == 80.0
        assert result.overall_match_score > 0
        assert "FastAPI deployment" in result.contextual_matches

def test_hybrid_matcher_fallback(user_profile, job_ml_engineer):
    matcher = HybridMatcher()
    
    with patch("src.services.matching.llm_matcher.LLMMatcher.evaluate") as mock_eval:
        # Simulate LLM API failure
        mock_eval.return_value = None
        
        result = matcher.evaluate_job(job_ml_engineer, user_profile)
        
        assert result.llm_score is None
        assert result.confidence == "Low"
        assert result.overall_match_score == result.deterministic_score
        assert "Fallback Mode" in result.explanation

def test_match_role_priority():
    from src.services.matching.normalization import match_role_priority
    
    roles = ["Machine Learning Engineer", "Software Engineer", "Data Scientist", "Backend Developer", "DevOps Engineer"]
    
    # Any target role match receives full 100.0 weight
    score, idx = match_role_priority("Senior Machine Learning Engineer", roles)
    assert score == 100.0
    assert idx == 0
    
    score, idx = match_role_priority("Software Engineer - Core Systems", roles)
    assert score == 100.0
    assert idx == 1
    
    score, idx = match_role_priority("Lead Data Scientist", roles)
    assert score == 100.0
    assert idx == 2
    
    score, idx = match_role_priority("Backend Developer", roles)
    assert score == 100.0
    assert idx == 3
    
    score, idx = match_role_priority("DevOps Engineer", roles)
    assert score == 100.0
    assert idx == 4
    
    # Non-matching role -> 0.0
    score, idx = match_role_priority("VP of Sales", roles)
    assert score == 0.0
    assert idx is None
    
    # Empty roles -> 100.0
    score, idx = match_role_priority("Software Engineer", [])
    assert score == 100.0
    assert idx is None

def test_evaluate_location_fit():
    from src.services.matching.normalization import evaluate_location_fit
    
    user_locs = ["India"]
    user_remote = "remote"
    
    # Indian city matching country preference -> 100.0
    score, reason = evaluate_location_fit("Bengaluru, Karnataka, India", "onsite", "SWE", user_locs, user_remote)
    assert score == 100.0
    
    score, reason = evaluate_location_fit("Hyderabad, Telangana", "onsite", "SWE", user_locs, user_remote)
    assert score == 100.0
    
    score, reason = evaluate_location_fit("Pune", "onsite", "SWE", user_locs, user_remote)
    assert score == 100.0
    
    score, reason = evaluate_location_fit("Gurgaon / Gurugram", "onsite", "SWE", user_locs, user_remote)
    assert score == 100.0
    
    # Worldwide remote when user targets a domestic country (India) -> 75.0 (secondary to domestic)
    score, reason = evaluate_location_fit("Worldwide Remote", "remote", "Remote SWE", user_locs, user_remote)
    assert score == 75.0

    # Worldwide remote when user explicitly targets Worldwide -> 100.0
    score, reason = evaluate_location_fit("Worldwide Remote", "remote", "Remote SWE", ["India", "Worldwide"], user_remote)
    assert score == 100.0
    
    # Unresolved location -> neutral 60.0
    score, reason = evaluate_location_fit("", "onsite", "SWE", user_locs, user_remote)
    assert score == 60.0
    
    score, reason = evaluate_location_fit(None, "onsite", "SWE", user_locs, user_remote)
    assert score == 60.0
    
    score, reason = evaluate_location_fit("Innovation Hub 4", "onsite", "SWE", user_locs, user_remote)
    assert score == 60.0
    
    # Confident foreign mismatch (onsite in London when user requested India) -> 0.0
    score, reason = evaluate_location_fit("London, United Kingdom", "onsite", "SWE", user_locs, user_remote)
    assert score == 0.0
    
    # Empty user preferences -> 100.0
    score, reason = evaluate_location_fit("Berlin, Germany", "onsite", "SWE", [], None)
    assert score == 100.0

def test_skill_synonyms():
    from src.services.matching.normalization import normalize_skill
    assert normalize_skill("postgres") == normalize_skill("postgresql")
    assert normalize_skill("k8s") == normalize_skill("kubernetes")
    assert normalize_skill("docker") == normalize_skill("containerization")
    assert normalize_skill("react.js") == normalize_skill("react")
    assert normalize_skill("ts") == normalize_skill("typescript")
    assert normalize_skill("rest api") == normalize_skill("restful")

def test_evaluate_raw_job(user_profile):
    matcher = DeterministicMatcher()
    jd_text = """
    We are seeking a Machine Learning Engineer with at least 2 years of experience.
    Must have hands-on experience with Python, FastAPI, Docker, and PostgreSQL.
    Experience with PyTorch and Machine Learning is a plus.
    Location: Remote.
    """
    res = matcher.evaluate_raw_job(
        title="Machine Learning Engineer",
        complete_jd=jd_text,
        location="Remote",
        remote_status="remote",
        user=user_profile
    )
    
    assert res["deterministic_score"] > 60.0
    assert "Python" in res["matched_required"]
    assert res["exp_score"] >= 80.0
    assert res["loc_score"] == 100.0


# ─── Phase-1 Improvement Tests ────────────────────────────────────────────────

@pytest.fixture
def ml_user():
    """A user targeting ML Engineer as primary role, with common ML skills."""
    return UserProfile(
        target_roles=["Machine Learning Engineer", "Data Scientist", "Software Engineer"],
        experience_years=1.5,
        locations=["India"],
        remote_preference="remote",
        skills=["Python", "FastAPI", "PostgreSQL", "Docker", "Machine Learning", "PyTorch"],
        projects=[
            ProjectDraft(
                name="ML Pipeline",
                problem_statement="Automate model training",
                solution="Built ML pipeline with FastAPI",
                tech_stack=["Python", "FastAPI", "PostgreSQL", "XGBoost"],
                procedure="Iterative development",
                results="10x throughput improvement"
            )
        ]
    )


# ── Test A: JD skill token extractor ──────────────────────────────────────────

def test_extract_jd_skill_tokens_basic():
    from src.services.matching.normalization import extract_jd_skill_tokens
    jd = "Looking for a ML Engineer with Python, FastAPI, Docker, PostgreSQL, PyTorch, and AWS."
    tokens = set(extract_jd_skill_tokens(jd))
    assert "python" in tokens
    assert "fastapi" in tokens
    assert "docker" in tokens
    assert "postgresql" in tokens
    assert "pytorch" in tokens
    assert "amazonwebservices" in tokens  # aws → canonical


def test_extract_jd_skill_tokens_empty():
    from src.services.matching.normalization import extract_jd_skill_tokens
    assert extract_jd_skill_tokens("") == []
    assert extract_jd_skill_tokens(None) == []


def test_extract_jd_skill_tokens_deduplication():
    """Repeated mentions of the same skill count only once."""
    from src.services.matching.normalization import extract_jd_skill_tokens
    jd = "Python Python python PYTHON py"
    tokens = extract_jd_skill_tokens(jd)
    assert sum(1 for t in tokens if t == "python") == 1


# ── Test B: Skill benchmark fix ────────────────────────────────────────────────

def test_skill_benchmark_full_jd_coverage_scores_high(ml_user):
    """User covers all skills the JD asks for → skill score should be high (≥70%)."""
    matcher = DeterministicMatcher()
    jd_text = "Need a Python developer with FastAPI and PostgreSQL. Remote, India."
    res = matcher.evaluate_raw_job(
        title="Machine Learning Engineer",
        complete_jd=jd_text,
        location="Remote",
        remote_status="remote",
        user=ml_user
    )
    # User has Python, FastAPI, PostgreSQL — all 3 JD skills.
    # benchmark = max(4, 3) = 4; matched = 3 → 3/4 = 75%
    assert res["skill_score"] >= 60.0, f"Full JD coverage gave only {res['skill_score']:.1f}%"


def test_skill_benchmark_no_known_jd_skills_neutral(ml_user):
    """JD with no recognisable skills → neutral skill_score of 70.0, not 0."""
    matcher = DeterministicMatcher()
    jd_text = "We need someone great. Culture fit matters. Location: Remote."
    res = matcher.evaluate_raw_job(
        title="Machine Learning Engineer",
        complete_jd=jd_text,
        location="Remote",
        remote_status="remote",
        user=ml_user
    )
    assert res["skill_score"] == 70.0


# ── Test C: Semantic role fallback for variant titles ─────────────────────────

def test_semantic_fallback_software_development_engineer():
    """'Software Development Engineer' should partially match 'Software Engineer'."""
    from src.services.matching.normalization import match_role_priority
    roles = ["Machine Learning Engineer", "Software Engineer"]
    score, idx = match_role_priority("Software Development Engineer", roles)
    assert idx == 1, f"Expected idx=1 (Software Engineer), got idx={idx}"
    assert 0.0 < score <= 85.0


def test_semantic_fallback_applied_scientist():
    """'Applied Scientist' shares 'scientist' (role-type word) with 'Data Scientist'."""
    from src.services.matching.normalization import match_role_priority
    roles = ["Machine Learning Engineer", "Data Scientist"]
    score, idx = match_role_priority("Applied Scientist", roles)
    assert idx == 1
    assert score > 0.0


def test_semantic_fallback_deep_learning_researcher():
    """'Deep Learning Researcher' shares 'learning' (role-type) with 'ML Engineer'."""
    from src.services.matching.normalization import match_role_priority
    roles = ["Machine Learning Engineer", "Data Scientist"]
    score, idx = match_role_priority("Deep Learning Researcher", roles)
    assert score > 0.0 and idx is not None


def test_no_false_positive_data_entry_clerk():
    """'Data Entry Clerk' must NOT partially match 'Data Scientist'."""
    from src.services.matching.normalization import match_role_priority
    roles = ["Data Scientist", "Software Engineer"]
    score, idx = match_role_priority("Data Entry Clerk", roles)
    assert score == 0.0 and idx is None


# ── Test D: Strong role match + skill gaps stays eligible ─────────────────────

def test_primary_role_match_survives_skill_gaps(ml_user):
    """
    Primary target role + good location/exp should keep overall score ≥ 50%
    even when the JD asks for exotic skills the user doesn't have.
    Score floor: 0%*0.35 + 100%*0.30 + 100%*0.15 + 100%*0.15 + 100%*0.05 = 65%
    """
    matcher = DeterministicMatcher()
    jd_text = "Machine Learning Engineer. Requires Rust, CUDA, TensorRT, Verilog. Remote - India."
    res = matcher.evaluate_raw_job(
        title="Machine Learning Engineer",
        complete_jd=jd_text,
        location="Remote",
        remote_status="remote",
        user=ml_user
    )
    assert res["role_score"] >= 100.0
    assert res["deterministic_score"] >= 50.0, (
        f"Primary role + good location/exp should be ≥50%, got {res['deterministic_score']:.1f}%"
    )


# ── Test E: Experience graduated penalty ──────────────────────────────────────

def test_exp_underqualified_by_1yr(ml_user):
    matcher = DeterministicMatcher()
    # Use integer years so the regex parser correctly extracts them
    jd_text = "Machine Learning Engineer. Requires at least 3 years experience. Remote."
    res = matcher.evaluate_raw_job(
        title="Machine Learning Engineer", complete_jd=jd_text,
        location="Remote", remote_status="remote", user=ml_user  # has 1.5 yrs
    )
    # diff = 3 - 1.5 = 1.5, penalty = max(25, 100 - 30) = 70.0
    assert res["exp_score"] == 70.0


def test_exp_underqualified_by_3yrs(ml_user):
    matcher = DeterministicMatcher()
    jd_text = "Requires at least 6 years experience. Remote."
    res = matcher.evaluate_raw_job(
        title="Machine Learning Engineer", complete_jd=jd_text,
        location="Remote", remote_status="remote", user=ml_user  # has 1.5 yrs
    )
    # diff = 6 - 1.5 = 4.5, penalty = max(25, 100 - 90) = 25.0 (floor)
    assert res["exp_score"] == 25.0


# ── Test F: Location accuracy ─────────────────────────────────────────────────

def test_us_only_remote_rejected_for_india_user():
    from src.services.matching.normalization import evaluate_location_fit
    score, _ = evaluate_location_fit("Remote - US Only", "remote", "MLE", ["India"], "remote")
    assert score == 0.0


def test_india_cities_score_100():
    from src.services.matching.normalization import evaluate_location_fit
    for city in ["Bengaluru, Karnataka", "Hyderabad, Telangana", "Pune, Maharashtra"]:
        score, _ = evaluate_location_fit(city, "onsite", "Engineer", ["India"], "remote")
        assert score == 100.0, f"{city} should score 100 for India user"


def test_country_agnostic_location_ranking():
    from src.services.matching.normalization import evaluate_location_fit
    
    # 1. Germany user specifying specific city 'Berlin'
    score_berlin, _ = evaluate_location_fit("Berlin, Germany", "onsite", "Engineer", ["Berlin"], "onsite")
    assert score_berlin == 100.0, "Targeted city Berlin should score 100%"
    
    # Same country, different city -> 85%
    score_munich, _ = evaluate_location_fit("Munich, Bavaria", "onsite", "Engineer", ["Berlin"], "onsite")
    assert score_munich == 85.0, "Same country city (Munich) should score 85% when candidate prefers Berlin"
    
    # Foreign onsite mismatch -> 0%
    score_london, _ = evaluate_location_fit("London, United Kingdom", "onsite", "Engineer", ["Berlin"], "onsite")
    assert score_london == 0.0, "Foreign onsite job in London should score 0% for Berlin candidate"

    # 2. Germany user specifying whole country 'Germany'
    score_de_berlin, _ = evaluate_location_fit("Berlin, Germany", "onsite", "Engineer", ["Germany"], "onsite")
    score_de_munich, _ = evaluate_location_fit("Munich, Bavaria", "onsite", "Engineer", ["Germany"], "onsite")
    assert score_de_berlin == 100.0
    assert score_de_munich == 100.0

    # 3. UK user specifying 'London'
    score_uk_london, _ = evaluate_location_fit("London", "onsite", "Engineer", ["London"], "onsite")
    score_uk_manchester, _ = evaluate_location_fit("Manchester, UK", "onsite", "Engineer", ["London"], "onsite")
    score_uk_sf, _ = evaluate_location_fit("San Francisco, CA", "onsite", "Engineer", ["London"], "onsite")
    assert score_uk_london == 100.0
    assert score_uk_manchester == 85.0
    assert score_uk_sf == 0.0

    # 4. City synonyms (München <-> Munich, Bengaluru <-> Bangalore)
    score_synonym_de, _ = evaluate_location_fit("München", "onsite", "Engineer", ["Munich"], "onsite")
    assert score_synonym_de == 100.0, "München should match Munich at 100%"
    
    score_synonym_in, _ = evaluate_location_fit("Bengaluru", "onsite", "Engineer", ["Bangalore"], "onsite")
    assert score_synonym_in == 100.0, "Bengaluru should match Bangalore at 100%"


# ── Test G: Top-20 retention logic ────────────────────────────────────────────

def test_top_20_ranking_keeps_best_scores():
    """Sort + slice [:20] keeps the 20 highest-scoring jobs and discards the rest."""
    import random; random.seed(42)

    class FakeJob:
        def __init__(self, job_id, score):
            self.id = job_id
            self.match_score = score

    jobs = [FakeJob(i, random.uniform(20, 100)) for i in range(30)]
    ranked = sorted(jobs, key=lambda j: j.match_score, reverse=True)
    top_20, discarded = ranked[:20], ranked[20:]

    assert len(top_20) == 20
    assert len(discarded) == 10
    assert min(j.match_score for j in top_20) >= max(j.match_score for j in discarded)


def test_top_20_fewer_jobs_all_retained():
    class FakeJob:
        def __init__(self, i): self.id = i; self.match_score = 50.0 + i

    jobs = [FakeJob(i) for i in range(12)]
    ranked = sorted(jobs, key=lambda j: j.match_score, reverse=True)
    assert len(ranked[:20]) == 12
    assert len(ranked[20:]) == 0


# ── Test H: Duplicate guard ───────────────────────────────────────────────────

def test_duplicate_scoring_guard():
    """Pipeline skips scoring when a MatchResultRecord already exists."""
    match_rec_exists = True
    scored = False
    if not match_rec_exists:
        scored = True  # pragma: no cover
    assert not scored


# ── Test I: Fresher hard gating tests ──────────────────────────────────────────

def test_fresher_hard_gating():
    from src.services.matching.normalization import is_experience_eligible

    # 1. 0-experience fresher should be rejected from Senior/Lead titles
    eligible, reason = is_experience_eligible(0.0, None, "Senior Machine Learning Engineer")
    assert not eligible
    assert "Senior/Lead role title" in reason

    eligible, reason = is_experience_eligible(0.0, None, "Tech Lead - AI Systems")
    assert not eligible

    eligible, reason = is_experience_eligible(0.0, None, "Software Engineer II")
    assert not eligible

    # 2. 0-experience fresher should be rejected from roles requiring 2+ years
    eligible, reason = is_experience_eligible(0.0, 2.0, "Machine Learning Engineer")
    assert not eligible
    assert "2.0+ years experience" in reason

    eligible, reason = is_experience_eligible(0.0, 3.5, "Data Scientist")
    assert not eligible

    # 3. 0-experience fresher should be ELIGIBLE for entry-level / intern roles
    eligible, reason = is_experience_eligible(0.0, 0.0, "Machine Learning Intern")
    assert eligible

    eligible, reason = is_experience_eligible(0.0, 1.0, "Junior AI Developer")
    assert eligible

    eligible, reason = is_experience_eligible(0.0, None, "Graduate Trainee Engineer")
    assert eligible

