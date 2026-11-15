from pydantic import BaseModel, Field
from typing import List, Dict, Optional

class TailoredSummary(BaseModel):
    text: str = Field(..., description="The professional summary text tailored to the JD")
    source_facts: List[str] = Field(default_factory=list, description="Traceability to underlying Profile/MatchResult data")

class TailoredBullet(BaseModel):
    text: str = Field(..., description="The tailored bullet point text")
    source_facts: List[str] = Field(default_factory=list, description="Traceability to underlying factual data")

class TailoredProject(BaseModel):
    project_id: Optional[int] = None
    project_name: str
    bullets: List[TailoredBullet]

class TailoredExperience(BaseModel):
    company: str
    title: str
    bullets: List[TailoredBullet]

class TailoredResumeContent(BaseModel):
    """
    The generated, structurally formatted content for a resume. 
    Does not contain ATS analysis directly.
    """
    summary: TailoredSummary
    skills: Dict[str, List[str]] = Field(default_factory=dict, description="e.g. {'Languages': ['Python', 'SQL']}")
    experience: List[TailoredExperience] = Field(default_factory=list)
    projects: List[TailoredProject] = Field(default_factory=list)
    education: List[str] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    coursework: List[str] = Field(default_factory=list)
    achievements: List[str] = Field(default_factory=list)
    other_sections: Dict[str, List[str]] = Field(default_factory=dict, description="Escape hatch for future template-supported sections")

class ATSOptimizationResult(BaseModel):
    """
    Internal evaluation of how well the generated content aligns with the JD
    without using hallucinated data.
    """
    important_jd_terms: List[str] = Field(default_factory=list, description="Important keywords from the JD")
    supported_terms: List[str] = Field(default_factory=list, description="JD keywords that the user actually possesses")
    supported_terms_used: List[str] = Field(default_factory=list, description="Supported keywords successfully used in the resume")
    supported_terms_not_used: List[str] = Field(default_factory=list, description="Supported keywords omitted (e.g. for brevity or flow)")
    unsupported_terms_excluded: List[str] = Field(default_factory=list, description="Keywords requested by JD but not present in user profile, safely excluded")
    
    required_terms_missing: List[str] = Field(default_factory=list, description="Gap analysis: required skills missing from the user's profile/resume")
    preferred_terms_missing: List[str] = Field(default_factory=list, description="Gap analysis: preferred skills missing from the user's profile/resume")
    unsupported_claims_detected: List[str] = Field(default_factory=list, description="Hallucinations: JD terms used in the resume that the user doesn't possess. Should be empty.")
    
    required_skill_coverage: float = Field(..., description="Percentage (0-100) of required skills covered")
    preferred_skill_coverage: float = Field(..., description="Percentage (0-100) of preferred skills covered")
    
    keyword_overuse_flags: List[str] = Field(default_factory=list, description="Flags for keyword stuffing (e.g., 'Python is used 15 times')")
    structural_flags: List[str] = Field(default_factory=list, description="Flags if standard sections (like summary or projects) are missing")

class TailoringResult(BaseModel):
    """
    The final output combining the generated content and the ATS analysis.
    """
    resume_content: TailoredResumeContent
    ats_analysis: ATSOptimizationResult
