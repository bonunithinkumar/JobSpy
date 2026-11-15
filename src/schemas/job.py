from typing import Optional
from datetime import datetime
from pydantic import BaseModel

class JobCreate(BaseModel):
    title: str
    company: str
    location: str
    complete_jd: str
    application_url: Optional[str] = None
    source: Optional[str] = None

# A minimal response model for the job list
class JobSummary(BaseModel):
    id: int
    title: Optional[str] = None
    company: Optional[str] = None
    location: Optional[str] = None
    status: str
    match_score: Optional[float] = None
    application_url: Optional[str] = None
    date_discovered: Optional[datetime] = None
    is_new: Optional[bool] = False
    is_shortlisted: Optional[bool] = False
    has_tailored_resume: Optional[bool] = False
    source: Optional[str] = None

    class Config:
        from_attributes = True
