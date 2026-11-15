import os
from typing import List, Dict, Set
from src.schemas.jd import JobAnalysis
from src.schemas.matching import UserProfile
from src.services.matching.normalization import normalize_skill

class KeywordMapper:
    """
    Analyzes a Job Description against a UserProfile to determine which 
    required skills, preferred skills, and keywords are actually supported 
    by the user's factual data.
    """
    
    def __init__(self):
        pass

    def map_keywords(self, jd: JobAnalysis, user: UserProfile) -> Dict[str, List[str]]:
        """
        Returns a dictionary with:
        - supported_terms
        - unsupported_terms
        - missing_required
        - missing_preferred
        - important_jd_terms
        """
        # Aggregate all JD terms
        important_jd_terms = []
        if jd.required_skills: important_jd_terms.extend(jd.required_skills)
        if jd.preferred_skills: important_jd_terms.extend(jd.preferred_skills)
        if jd.keywords: important_jd_terms.extend(jd.keywords)
        
        # Deduplicate while preserving order
        seen = set()
        unique_jd_terms = []
        for term in important_jd_terms:
            if term.lower() not in seen:
                seen.add(term.lower())
                unique_jd_terms.append(term)
                
        # Aggregate user skills
        user_skills_normalized = {normalize_skill(s) for s in user.skills}
        
        # Also aggregate project tech stacks/keywords as evidence
        project_skills_normalized = set()
        for p in user.projects:
            if p.tech_stack:
                for ts in p.tech_stack:
                    project_skills_normalized.add(normalize_skill(ts))
            if p.keywords:
                for kw in p.keywords:
                    project_skills_normalized.add(normalize_skill(kw))
                    
        all_user_evidence = user_skills_normalized.union(project_skills_normalized)
        
        supported = []
        unsupported = []
        
        for term in unique_jd_terms:
            if normalize_skill(term) in all_user_evidence:
                supported.append(term)
            else:
                unsupported.append(term)
                
        # Gap analysis
        missing_req = [req for req in jd.required_skills if normalize_skill(req) not in all_user_evidence]
        missing_pref = [pref for pref in jd.preferred_skills if normalize_skill(pref) not in all_user_evidence]
        
        return {
            "important_jd_terms": unique_jd_terms,
            "supported_terms": supported,
            "unsupported_terms": unsupported,
            "missing_required": missing_req,
            "missing_preferred": missing_pref
        }
