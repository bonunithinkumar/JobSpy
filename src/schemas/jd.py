from typing import List, Optional
from pydantic import BaseModel, Field

class JobAnalysis(BaseModel):
    job_title: Optional[str] = Field(None, description="The official job title")
    company_name: Optional[str] = Field(None, description="The name of the company hiring")
    location: Optional[str] = Field(None, description="The location of the job")
    remote_status: Optional[str] = Field(None, description="One of: 'remote', 'hybrid', 'onsite', or 'unknown'")
    employment_type: Optional[str] = Field(None, description="E.g., Full-time, Part-time, Contract, Internship")
    
    experience_min_years: Optional[float] = Field(None, description="Minimum years of experience required (numeric only)")
    experience_max_years: Optional[float] = Field(None, description="Maximum years of experience required (numeric only)")
    
    required_skills: List[str] = Field(default_factory=list, description="Skills explicitly marked as required, mandatory, must-have, etc.")
    preferred_skills: List[str] = Field(default_factory=list, description="Skills explicitly marked as preferred, nice-to-have, bonus, plus, etc.")
    
    responsibilities: List[str] = Field(default_factory=list, description="The responsibilities or duties of the role")
    qualifications: List[str] = Field(default_factory=list, description="Qualifications like degree requirements, background, etc.")
    
    education_requirements: List[str] = Field(default_factory=list, description="Explicit education requirements, e.g., Bachelor's, Master's")
    certifications: List[str] = Field(default_factory=list, description="Explicit certifications required or preferred")
    
    domain: Optional[str] = Field(None, description="The domain of the job (e.g., Machine Learning, Software Engineering, Data Science)")
    keywords: List[str] = Field(default_factory=list, description="Normalized keywords extracted ONLY from information actually present in the JD")
    
    other_requirements: List[str] = Field(default_factory=list, description="Any other requirements not fitting the above categories")
