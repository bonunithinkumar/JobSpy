"""
Debug / Manual Testing Routers

These stateless endpoints accept raw data payloads and are NOT called by the frontend.
They exist for manual testing via curl/Postman/Swagger UI to invoke individual pipeline
stages in isolation without requiring database state.

They are intentionally separated from the main routers to keep the primary API surface clean.
"""
from typing import List
from fastapi import APIRouter, HTTPException

from src.schemas.matching import MatchResult
from src.schemas.selection import ProjectRelevanceResult
from src.schemas.tailoring import TailoringResult
from src.schemas.validation import FactCheckResult
from src.api.schemas import MatchRequest, SelectionRequest, TailoringRequest, FactCheckRequest
from src.services.matching.matcher import HybridMatcher
from src.services.selection.selector import ProjectSelector
from src.services.tailoring.tailor import ResumeTailor
from src.services.validation.fact_checker import FactChecker

router = APIRouter(tags=["Debug Tools"])


@router.post("/api/matching/analyze", response_model=MatchResult)
def debug_match_job(request: MatchRequest):
    """
    [Debug] Evaluates how well a user's profile matches a JobAnalysis.
    Accepts raw payloads — no database interaction.
    """
    try:
        matcher = HybridMatcher()
        result = matcher.evaluate_job(request.job, request.user)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Matching failed: {str(e)}")


@router.post("/api/projects/select", response_model=List[ProjectRelevanceResult])
def debug_select_projects(request: SelectionRequest):
    """
    [Debug] Evaluates and ranks a list of projects against a JobAnalysis.
    Accepts raw payloads — no database interaction.
    """
    try:
        selector = ProjectSelector()
        results = selector.evaluate_projects(request.job, request.projects)
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Project selection failed: {str(e)}")


@router.post("/api/resumes/tailor", response_model=TailoringResult)
def debug_tailor_resume(request: TailoringRequest):
    """
    [Debug] Tailors resume content based on a JobAnalysis, UserProfile, MatchResult, and top Projects.
    Accepts raw payloads — no database interaction.
    """
    try:
        tailor = ResumeTailor()
        result = tailor.tailor_resume(
            job=request.job,
            user=request.user,
            match_result=request.match_result,
            top_projects=request.top_projects
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Tailoring failed: {str(e)}")


@router.post("/api/resumes/fact-check", response_model=FactCheckResult)
def debug_fact_check_resume(request: FactCheckRequest):
    """
    [Debug] Validates a generated tailored resume against the factual baseline.
    Accepts raw payloads — no database interaction.
    """
    try:
        checker = FactChecker()
        result = checker.validate(request.tailoring_result, request.user)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Fact check failed: {str(e)}")
