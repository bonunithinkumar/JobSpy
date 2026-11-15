"""
Shared utility for building a UserProfile from the database.

Replaces the ~10 duplicated copies of UserProfile assembly logic that were
previously scattered across profile.py, jobs.py, pipeline.py, and cli/main.py.
"""
from sqlalchemy.orm import Session
from src.schemas.matching import UserProfile
from src.schemas.project import ProjectDraft
from src.services.project import ProjectService
from src.database.repositories.profile_repository import ProfileRepository


from src.services.discovery.direct_ats import DEFAULT_COMPANIES


def build_user_profile(db: Session) -> UserProfile:
    """
    Assembles a complete UserProfile by combining stored profile preferences
    with all Phase 1 project data from the database.

    This is the single source of truth for UserProfile construction.
    All routers, services, and CLI commands should use this instead of
    inline assembly.
    """
    # Load all projects and convert ORM objects to Pydantic ProjectDraft
    projects_db = ProjectService.list_projects(db)
    drafts = []
    for p in projects_db:
        p_dump = {
            "id": p.id,
            "name": p.name, "problem_statement": p.problem_statement,
            "solution": p.solution, "tech_stack": p.tech_stack,
            "procedure": p.procedure, "results": p.results,
            "description": p.description, "role": p.role,
            "architecture": p.architecture, "dataset": p.dataset,
            "algorithms": p.algorithms, "metrics": p.metrics,
            "challenges": p.challenges, "deployment": p.deployment,
            "links": p.links, "keywords": p.keywords, "domain": p.domain,
            "skills": getattr(p, "skills", None) or [],
            "suited_roles": getattr(p, "suited_roles", None) or [],
            "is_flagship": bool(getattr(p, "is_flagship", False))
        }
        drafts.append(ProjectDraft(**p_dump))

    # Load profile preferences
    db_profile = ProfileRepository.get_profile(db)

    return UserProfile(
        target_roles=db_profile.target_roles or [],
        experience_level=getattr(db_profile, "experience_level", None) or "fresher",
        experience_years=db_profile.experience_years,
        locations=db_profile.locations or [],
        remote_preference=db_profile.remote_preference,
        employment_types=db_profile.employment_types or [],
        projects=drafts,
        skills=db_profile.skills or [],
        education=db_profile.education or [],
        certifications=db_profile.certifications or [],
        min_match_score=getattr(db_profile, "min_match_score", None),
        tracked_companies=db_profile.tracked_companies if (getattr(db_profile, "tracked_companies", None) is not None and len(db_profile.tracked_companies) > 0) else DEFAULT_COMPANIES,
        enabled_adapters=getattr(db_profile, "enabled_adapters", None) or ["direct_ats"]
    )
