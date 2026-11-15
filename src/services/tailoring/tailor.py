from typing import List, Optional
from src.schemas.jd import JobAnalysis
from src.schemas.matching import UserProfile, MatchResult
from src.schemas.project import ProjectDraft
from src.schemas.tailoring import TailoringResult
from src.services.tailoring.keyword_mapper import KeywordMapper
from src.services.tailoring.llm_tailor import LLMTailor
from src.services.tailoring.ats_optimizer import ATSOptimizer

class ResumeTailor:
    """
    Orchestrates the resume tailoring process by combining the keyword mapper,
    LLM generator, and ATS optimizer. Supports both unified direct-LaTeX tailoring
    and structured JSON tailoring.
    """
    def __init__(self):
        self.mapper = KeywordMapper()
        self.llm = LLMTailor()
        self.optimizer = ATSOptimizer()
        
    def tailor_resume_latex(
        self,
        job: JobAnalysis,
        user: UserProfile,
        match_result: Optional[MatchResult],
        top_projects: List[ProjectDraft],
        template_latex: str
    ) -> str:
        """
        Tailors a resume directly into complete, compilable LaTeX code using the
        selected template and the candidate's verified profile facts.
        """
        # 1. Map Keywords
        keyword_map = self.mapper.map_keywords(job, user)
        
        # 2. Generate complete LaTeX source
        latex_source = self.llm.generate_latex(
            template_latex=template_latex,
            job=job,
            user=user,
            match_result=match_result,
            top_projects=top_projects,
            supported_terms=keyword_map.get("supported_terms", []),
            unsupported_terms=keyword_map.get("unsupported_terms", [])
        )
        return latex_source

    def tailor_resume(
        self,
        job: JobAnalysis,
        user: UserProfile,
        match_result: Optional[MatchResult],
        top_projects: List[ProjectDraft]
    ) -> TailoringResult:
        """
        Legacy structured JSON tailoring method for backwards compatibility.
        """
        # 1. Map Keywords
        keyword_map = self.mapper.map_keywords(job, user)
        
        # 2. Generate Content via LLM
        content = self.llm.generate_content(
            job=job,
            user=user,
            match_result=match_result,
            top_projects=top_projects,
            supported_terms=keyword_map["supported_terms"],
            unsupported_terms=keyword_map["unsupported_terms"]
        )
        
        # 3. Optimize & Validate against ATS
        ats_analysis = self.optimizer.evaluate(
            content=content,
            jd=job,
            keyword_map=keyword_map
        )
        
        return TailoringResult(
            resume_content=content,
            ats_analysis=ats_analysis
        )
