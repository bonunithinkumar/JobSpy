from typing import List, Optional
from pydantic import BaseModel, Field

class ProjectDraft(BaseModel):
    name: str = Field(..., description="The name of the project")
    problem_statement: str = Field(..., description="The problem the project solves")
    solution: str = Field(..., description="The solution implemented")
    tech_stack: List[str] = Field(..., description="List of technologies used")
    procedure: str = Field(..., description="The procedure or approach taken")
    results: str = Field(..., description="The end results or outcomes of the project")
    
    description: Optional[str] = Field(None, description="General description of the project")
    role: Optional[str] = Field(None, description="The role or contribution of the user")
    architecture: Optional[str] = Field(None, description="The architecture of the solution")
    dataset: Optional[str] = Field(None, description="Dataset or data source used")
    algorithms: Optional[List[str]] = Field(None, description="Algorithms or models used")
    metrics: Optional[List[str]] = Field(None, description="Metrics used to evaluate the project")
    challenges: Optional[str] = Field(None, description="Challenges faced and how they were solved")
    deployment: Optional[str] = Field(None, description="Deployment details")
    links: Optional[List[str]] = Field(None, description="Relevant links (e.g., GitHub, live site)")
    keywords: Optional[List[str]] = Field(None, description="Keywords relevant to the project")
    domain: Optional[str] = Field(None, description="Domain or industry of the project")
    skills: Optional[List[str]] = Field(default_factory=list, description="Extracted technical skills and tools")
    suited_roles: Optional[List[str]] = Field(default_factory=list, description="Job roles best suited for this project")
    is_flagship: Optional[bool] = Field(False, description="Whether this is a flagship / high-complexity project")

class ProjectDraftList(BaseModel):
    projects: List[ProjectDraft] = Field(..., description="List of extracted projects")
