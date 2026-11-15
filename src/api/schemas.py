from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict

from src.schemas.project import ProjectDraft
from src.schemas.jd import JobAnalysis
from src.schemas.matching import UserProfile, MatchResult
from src.schemas.tailoring import TailoringResult

class ProjectResponse(ProjectDraft):
    id: int
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class MatchRequest(BaseModel):
    job: JobAnalysis
    user: UserProfile

class SelectionRequest(BaseModel):
    job: JobAnalysis
    projects: List[ProjectDraft]

class TailoringRequest(BaseModel):
    job: JobAnalysis
    user: UserProfile
    match_result: MatchResult
    top_projects: List[ProjectDraft]

class FactCheckRequest(BaseModel):
    tailoring_result: TailoringResult
    user: UserProfile
