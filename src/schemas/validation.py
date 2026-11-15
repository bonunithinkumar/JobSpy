from pydantic import BaseModel, Field
from typing import List
from enum import Enum

class ValidationStatus(str, Enum):
    PASS = "PASS"
    REVIEW = "REVIEW"
    FAIL = "FAIL"

class FactCheckResult(BaseModel):
    status: ValidationStatus
    checked_items: int = 0
    issues: List[str] = Field(default_factory=list)
    
    unsupported_technologies: List[str] = Field(default_factory=list)
    unsupported_numbers: List[str] = Field(default_factory=list)
    unsupported_experience: List[str] = Field(default_factory=list)
    unsupported_certifications: List[str] = Field(default_factory=list)
    unsupported_project_claims: List[str] = Field(default_factory=list)
    
    uncertain_claims: List[str] = Field(default_factory=list)
    recommendation: str = ""
