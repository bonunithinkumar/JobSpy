from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from src.schemas.project import ProjectDraft

class UserProfile(BaseModel):
    """
    In-memory representation of the user for matching.
    Aggregates explicit preferences and Phase 1 project data.
    """
    target_roles: List[str] = Field(default_factory=list, description="Target job titles/roles")
    experience_level: Optional[str] = Field("fresher", description="Experience tier: 'internship', 'fresher', 'mid', 'high'")
    experience_years: Optional[float] = Field(None, description="Total years of experience")
    locations: List[str] = Field(default_factory=list, description="Preferred locations")
    remote_preference: Optional[str] = Field(None, description="E.g., 'remote', 'hybrid', 'onsite'")
    employment_types: List[str] = Field(default_factory=list, description="Preferred employment types")
    skills: List[str] = Field(default_factory=list, description="Aggregated skills from projects/profile")
    projects: List[ProjectDraft] = Field(default_factory=list, description="Phase 1 Project records")
    education: List[str] = Field(default_factory=list, description="Education background")
    certifications: List[str] = Field(default_factory=list, description="Certifications")
    min_match_score: Optional[float] = Field(None, description="Optional legacy threshold (deprecated)")
    tracked_companies: List[Dict[str, Any]] = Field(default_factory=list, description="Configured career boards to track [{'provider': 'greenhouse'|'lever'|'ashby', 'company': str}]")
    enabled_adapters: List[str] = Field(default_factory=lambda: ["direct_ats"], description="Active discovery adapters (e.g. 'direct_ats', 'apify_naukri', etc.)")

class MatchResult(BaseModel):
    """
    The final hybrid evaluation of Job Suitability.
    """
    overall_match_score: float = Field(..., description="0-100 hybrid score")
    deterministic_score: float = Field(..., description="0-100 objective score")
    llm_score: Optional[float] = Field(None, description="0-100 semantic score (if available)")
    
    role_fit: float = Field(..., description="0-100 score for role alignment")
    skill_match: float = Field(..., description="0-100 score for skill coverage")
    experience_fit: float = Field(..., description="0-100 score for experience alignment")
    location_fit: float = Field(..., description="0-100 score for location/remote alignment")
    preference_fit: float = Field(..., description="0-100 score for other preferences")
    
    matched_required_skills: List[str] = Field(default_factory=list)
    missing_required_skills: List[str] = Field(default_factory=list)
    matched_preferred_skills: List[str] = Field(default_factory=list)
    missing_preferred_skills: List[str] = Field(default_factory=list)
    
    strengths: List[str] = Field(default_factory=list, description="Objective and contextual strengths")
    gaps: List[str] = Field(default_factory=list, description="Objective and contextual gaps")
    contextual_matches: List[str] = Field(default_factory=list, description="Semantic matches found by LLM")
    contextual_gaps: List[str] = Field(default_factory=list, description="Semantic gaps found by LLM")
    
    recommendation: str = Field(..., description="Excellent Match, Strong Match, Good / Moderate Match, Weak Match, or Poor Match")
    explanation: str = Field(..., description="Human-readable explanation of the score and fit")
    confidence: str = Field(..., description="'High', 'Medium', or 'Low'")

class LLMMatchOutput(BaseModel):
    """
    The raw output expected from the LLM evaluator.
    """
    llm_score: float = Field(..., description="0-100 score evaluating semantic and contextual fit")
    reasoning: str = Field(..., description="Detailed explanation of the semantic fit, referencing specific projects and skills")
    contextual_matches: List[str] = Field(default_factory=list, description="Meaningful semantic relationships (e.g. 'XGBoost project demonstrates Machine Learning requirement')")
    contextual_gaps: List[str] = Field(default_factory=list, description="Significant semantic gaps")
    strengths: List[str] = Field(default_factory=list, description="Key contextual strengths")
    gaps: List[str] = Field(default_factory=list, description="Key contextual gaps")
    confidence: str = Field(..., description="'High', 'Medium', or 'Low' based on available info")
