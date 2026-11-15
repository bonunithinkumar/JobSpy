from typing import List, Optional
from pydantic import BaseModel, Field

class LLMProjectRelevanceOutput(BaseModel):
    llm_score: float = Field(..., description="0-100 score assessing the semantic/contextual strength of the project for the job")
    responsibility_relevance: float = Field(..., description="0-100 score on how well project duties align with job responsibilities")
    problem_solution_relevance: float = Field(..., description="0-100 score on how well the problem solved matches the job's domain")
    methodology_relevance: float = Field(..., description="0-100 score on how well the algorithms, architecture, or approach match")
    evidence_strength: str = Field(..., description="Must be 'Weak', 'Moderate', or 'Strong'. E.g. 'Strong' if it has measurable results, 'Weak' if it just drops a keyword.")
    
    contextual_matches: List[str] = Field(default_factory=list, description="Transferable skills or contextual relationships (e.g. FastAPI implies API development)")
    strengths: List[str] = Field(default_factory=list, description="Top reasons this project is strong evidence")
    weaknesses: List[str] = Field(default_factory=list, description="Gaps where the project doesn't fully demonstrate capabilities")
    
    confidence: str = Field(..., description="Must be 'High', 'Medium', or 'Low' based on detail provided in the project")
    explanation: str = Field(..., description="Concise explanation of the LLM's relevance evaluation")


class LLMProjectEvaluationItem(LLMProjectRelevanceOutput):
    project_name: str = Field(..., description="Exact name of the candidate project evaluated")


class MultiProjectRelevanceOutput(BaseModel):
    evaluations: List[LLMProjectEvaluationItem] = Field(
        default_factory=list,
        description="Relevance evaluations for each candidate project"
    )


class ProjectRelevanceResult(BaseModel):
    project_id: Optional[int] = None
    project_name: str
    final_relevance_score: float
    deterministic_score: float
    llm_score: Optional[float] = None
    
    # Dimensions (0-100)
    skill_relevance: float
    technology_relevance: float
    responsibility_relevance: float
    domain_relevance: float
    problem_solution_relevance: float
    methodology_relevance: float
    evidence_strength: str 
    
    matched_required_requirements: List[str] = Field(default_factory=list)
    matched_preferred_requirements: List[str] = Field(default_factory=list)
    uncovered_requirements: List[str] = Field(default_factory=list)
    contextual_matches: List[str] = Field(default_factory=list)
    
    strengths: List[str] = Field(default_factory=list)
    weaknesses: List[str] = Field(default_factory=list)
    explanation: str
    confidence: str 
    recommendation: str
