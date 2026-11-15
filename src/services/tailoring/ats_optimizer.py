import re
from typing import List, Dict
from src.schemas.jd import JobAnalysis
from src.schemas.tailoring import TailoredResumeContent, ATSOptimizationResult
from src.services.matching.normalization import normalize_skill

class ATSOptimizer:
    """
    Evaluates the generated TailoredResumeContent to ensure it adheres to ATS best practices,
    does not hallucinate unsupported terms, and maintains recruiter readability.
    """
    def __init__(self):
        pass
        
    def evaluate(
        self, 
        content: TailoredResumeContent, 
        jd: JobAnalysis, 
        keyword_map: Dict[str, List[str]]
    ) -> ATSOptimizationResult:
        
        # Flatten all resume content to a single string for keyword searching
        flat_text = content.summary.text.lower()
        for cat, skills in content.skills.items():
            for s in skills:
                flat_text += f" {s.lower()} "
        for p in content.projects:
            flat_text += f" {p.project_name.lower()} "
            for b in p.bullets:
                flat_text += f" {b.text.lower()} "
        for exp in content.experience:
            flat_text += f" {exp.company.lower()} {exp.title.lower()} "
            for b in exp.bullets:
                flat_text += f" {b.text.lower()} "
                
        # Analyze supported terms usage
        supported_used = []
        supported_not_used = []
        
        for term in keyword_map["supported_terms"]:
            # Simple substring search on normalized terms might be tricky for multi-word, 
            # but we use standard containment check
            if term.lower() in flat_text:
                supported_used.append(term)
            else:
                supported_not_used.append(term)
                
        # Analyze unsupported terms (Hallucination check)
        unsupported_excluded = []
        unsupported_detected = []
        
        for term in keyword_map["unsupported_terms"]:
            if term.lower() in flat_text:
                unsupported_detected.append(term)
            else:
                unsupported_excluded.append(term)
                
        # Coverage metrics (of the REQUIRED and PREFERRED skills that the user ACTUALLY POSSESSES)
        # Wait, coverage is usually calculated against the JD's requirements. 
        # If user doesn't have the skill, it's missing.
        
        req_missing = []
        for req in jd.required_skills:
            if req.lower() not in flat_text:
                req_missing.append(req)
                
        pref_missing = []
        for pref in jd.preferred_skills:
            if pref.lower() not in flat_text:
                pref_missing.append(pref)
                
        req_coverage = 0.0
        if jd.required_skills:
            req_coverage = ((len(jd.required_skills) - len(req_missing)) / len(jd.required_skills)) * 100
            
        pref_coverage = 0.0
        if jd.preferred_skills:
            pref_coverage = ((len(jd.preferred_skills) - len(pref_missing)) / len(jd.preferred_skills)) * 100
            
        # Keyword Overuse detection (Stuffing)
        # If a single keyword appears more than 7 times in a standard resume, it might be stuffed.
        overuse_flags = []
        for term in keyword_map["important_jd_terms"]:
            count = flat_text.count(term.lower())
            if count > 5:
                overuse_flags.append(f"Potential overuse: '{term}' appears {count} times.")
                
        # Structural flags
        structural_flags = []
        if not content.summary.text.strip():
            structural_flags.append("Missing professional summary.")
        if not content.skills:
            structural_flags.append("Missing skills section.")
        if not content.projects and not content.experience:
            structural_flags.append("Missing both projects and experience (no evidence).")
            
        return ATSOptimizationResult(
            important_jd_terms=keyword_map["important_jd_terms"],
            supported_terms=keyword_map["supported_terms"],
            supported_terms_used=supported_used,
            supported_terms_not_used=supported_not_used,
            unsupported_terms_excluded=unsupported_excluded,
            required_terms_missing=req_missing,
            preferred_terms_missing=pref_missing,
            unsupported_claims_detected=unsupported_detected,
            required_skill_coverage=round(req_coverage, 2),
            preferred_skill_coverage=round(pref_coverage, 2),
            keyword_overuse_flags=overuse_flags,
            structural_flags=structural_flags
        )
