import re
from typing import List, Tuple, Dict, Any, Set
from src.schemas.jd import JobAnalysis
from src.schemas.project import ProjectDraft
from src.services.matching.normalization import normalize_skill, SKILL_SYNONYMS

# Baseline common skills that carry standard 1.0 weight
COMMON_SKILLS: Set[str] = {
    "python", "git", "github", "sql", "html", "css", "c", "c++", "java", "javascript",
    "json", "rest api", "rest apis", "api", "apis", "oop", "dsa", "data structures",
    "algorithms", "unit testing", "debugging", "problem solving", "linux", "bash",
    "object oriented programming", "software engineering", "frontend", "backend"
}

# Semantic Role Clusters for role-title affinity calculation
SEMANTIC_ROLE_CLUSTERS = [
    (
        ["ai", "machine learning", "ml", "ai engineer", "ai developer", "artificial intelligence", "genai", "generative ai", "llm", "deep learning", "nlp", "computer vision"],
        r'\b(machine\s+learning|ml\b|ai\s+engineer|ai\s+developer|artificial\s+intelligence|deep\s+learning|generative\s+ai|genai|llm|llms|nlp|computer\s+vision|applied\s+ai)\b'
    ),
    (
        ["software engineer", "swe", "sde", "software developer", "full stack", "fullstack", "full stack engineer", "full stack developer", "application engineer"],
        r'\b(software\s+(?:engineer|developer|development\s+engineer)|swe\b|sde\b|full\s*stack(?:\s+(?:developer|engineer))?|application\s+engineer)\b'
    ),
    (
        ["backend", "backend developer", "backend engineer", "back-end", "systems engineer", "api engineer", "python developer", "python engineer"],
        r'\b(backend|back-end|systems\s+engineer|api\s+(?:engineer|developer)|server\s+engineer|python\s+(?:engineer|developer)|cloud\s+(?:backend|engineer))\b'
    ),
    (
        ["data scientist", "data science", "applied scientist", "decision scientist", "research scientist", "statistician"],
        r'\b(data\s+scientist|data\s+science|applied\s+scientist|decision\s+scientist|research\s+scientist|statistician)\b'
    ),
    (
        ["data analyst", "business analyst", "data analytics", "bi developer", "bi analyst", "business intelligence", "analytics engineer", "reporting analyst", "product analyst"],
        r'\b(data\s+analyst|business\s+analyst|data\s+analytics|bi\s+developer|bi\s+analyst|business\s+intelligence|analytics\s+engineer|reporting\s+analyst|product\s+analyst)\b'
    ),
    (
        ["data engineer", "data engineering", "big data", "etl developer", "data platform", "database engineer", "sql developer"],
        r'\b(data\s+engineer|data\s+engineering|big\s+data|etl\s+developer|data\s+platform|database\s+engineer|sql\s+developer)\b'
    ),
    (
        ["devops", "cloud engineer", "cloud architect", "sre", "site reliability engineer", "platform engineer", "infrastructure engineer", "sysadmin"],
        r'\b(devops|cloud\s+engineer|cloud\s+architect|sre\b|site\s+reliability|platform\s+engineer|infrastructure\s+engineer|sysadmin)\b'
    ),
    (
        ["frontend", "front-end", "frontend developer", "frontend engineer", "react developer", "ui engineer", "web developer"],
        r'\b(frontend|front-end|ui\s+engineer|react\s+developer|web\s+developer)\b'
    )
]

def get_skill_weight(norm_skill: str) -> float:
    """
    Assigns higher weight (2.0x) to specialized/rare skills (e.g. FAISS, SHAP, XGBoost, FastAPI)
    versus standard baseline skills (e.g. Python, Git, SQL) which receive 1.0x.
    """
    return 1.0 if norm_skill in COMMON_SKILLS else 2.0

class DeterministicRelevanceEvaluator:
    """
    Pure Python deterministic project relevance evaluator.
    Computes fit based on:
    1. Rare-skill weighted overlap (specialized skills weighted higher)
    2. Role-title affinity (using semantic clusters and suited_roles)
    3. Flagship project bonus (+10 pts)
    4. Thin JD fallback (roles + flagship bonus when skills are sparse)
    """

    def __init__(self):
        self.SKILL_WEIGHT = 0.50
        self.ROLE_WEIGHT = 0.35
        self.DOMAIN_WEIGHT = 0.15
        self.FLAGSHIP_BONUS = 10.0

    def calculate_role_affinity(self, job_title: str, project: ProjectDraft) -> float:
        """
        Calculates role-title affinity between the job title and the project's suited roles.
        """
        if not job_title:
            return 50.0

        title_lower = job_title.strip().lower()
        
        # Check project's suited roles first
        candidate_roles = list(project.suited_roles or [])
        if project.role:
            candidate_roles.append(project.role)
        if not candidate_roles:
            candidate_roles = ["Software Engineer", "Python Developer"]

        best_score = 25.0

        for role_name in candidate_roles:
            r_lower = role_name.strip().lower()
            
            # Exact or substring match
            if r_lower in title_lower or title_lower in r_lower:
                return 100.0
                
            # Cluster match
            for triggers, regex_pattern in SEMANTIC_ROLE_CLUSTERS:
                role_matches_cluster = any(trig in r_lower for trig in triggers)
                title_matches_cluster = bool(re.search(regex_pattern, title_lower))
                if role_matches_cluster and title_matches_cluster:
                    return 100.0

            # Partial word overlap
            r_words = set(re.findall(r'\b[a-z]{3,}\b', r_lower))
            t_words = set(re.findall(r'\b[a-z]{3,}\b', title_lower))
            overlap = r_words & t_words
            if overlap:
                best_score = max(best_score, 75.0)

        return best_score

    def evaluate(self, job: JobAnalysis, project: ProjectDraft) -> Dict[str, Any]:
        """
        Evaluates the objective fit of a single project against the job.
        Zero LLM calls, highly accurate, deterministic scoring.
        """
        # 1. Aggregate Project Vocabulary
        project_skills_raw = set(project.skills or [])
        if project.tech_stack:
            project_skills_raw.update(project.tech_stack)
        if project.algorithms:
            project_skills_raw.update(project.algorithms)
        if project.keywords:
            project_skills_raw.update(project.keywords)

        norm_project_skills = {normalize_skill(s) for s in project_skills_raw if s}

        # 2. Weighted Skill Overlap with Rare-Skill Boost
        def compute_weighted_overlap(target_skills: List[str]):
            if not target_skills:
                return 100.0, [], []
            
            matched = []
            missing = []
            matched_weight = 0.0
            total_weight = 0.0

            for s in target_skills:
                norm_s = normalize_skill(s)
                w = get_skill_weight(norm_s)
                total_weight += w

                # Check if norm_s is in project skills or synonyms match
                synonym_canonical = SKILL_SYNONYMS.get(norm_s, norm_s)
                is_match = (
                    norm_s in norm_project_skills or
                    synonym_canonical in norm_project_skills or
                    any(norm_s in ps or ps in norm_s for ps in norm_project_skills)
                )

                if is_match:
                    matched.append(s)
                    matched_weight += w
                else:
                    missing.append(s)

            score = (matched_weight / total_weight * 100.0) if total_weight > 0 else 100.0
            return score, matched, missing

        req_score, req_matched, req_missing = compute_weighted_overlap(job.required_skills)
        pref_score, pref_matched, pref_missing = compute_weighted_overlap(job.preferred_skills)

        # 3. Role-Title Affinity
        role_affinity = self.calculate_role_affinity(job.job_title, project)

        # 4. Domain Overlap
        domain_score = 50.0
        if job.domain and project.domain:
            norm_jd_dom = normalize_skill(job.domain)
            norm_proj_dom = normalize_skill(project.domain)
            if norm_jd_dom in norm_proj_dom or norm_proj_dom in norm_jd_dom:
                domain_score = 100.0
            else:
                domain_score = 40.0
        elif not job.domain:
            # If job didn't specify domain, don't penalize
            domain_score = 80.0

        # 5. Flagship Bonus
        is_flagship = bool(getattr(project, "is_flagship", False))
        flagship_bonus = self.FLAGSHIP_BONUS if is_flagship else 0.0

        # 6. Thin JD Fallback Detection
        total_jd_skills = len(job.required_skills or []) + len(job.preferred_skills or [])
        is_thin_jd = total_jd_skills < 2

        if is_thin_jd:
            # Fall back to role affinity plus flagship bonus and domain
            skill_relevance = 60.0
            final_score = (role_affinity * 0.60) + (domain_score * 0.30) + (skill_relevance * 0.10) + flagship_bonus
        else:
            if job.required_skills and job.preferred_skills:
                skill_relevance = (req_score * 0.75) + (pref_score * 0.25)
            elif job.required_skills:
                skill_relevance = req_score
            else:
                skill_relevance = pref_score

            final_score = (
                (skill_relevance * self.SKILL_WEIGHT) +
                (role_affinity * self.ROLE_WEIGHT) +
                (domain_score * self.DOMAIN_WEIGHT) +
                flagship_bonus
            )

        final_score = max(0.0, min(100.0, final_score))

        # Strengths & explanations
        strengths = []
        if req_matched:
            strengths.append(f"Demonstrates required skill(s): {', '.join(req_matched[:4])}")
        if is_flagship:
            strengths.append("Flagship production-grade project with strong metrics/deployment")
        if role_affinity >= 80:
            strengths.append(f"High role affinity for '{job.job_title}'")

        weaknesses = []
        if req_missing:
            weaknesses.append(f"Does not cover required skill(s): {', '.join(req_missing[:3])}")

        explanation_parts = [
            f"Deterministic Score: {final_score:.1f}%",
            f"Skill Overlap: {skill_relevance:.1f}%",
            f"Role Affinity: {role_affinity:.1f}%"
        ]
        if is_flagship:
            explanation_parts.append("+10 Flagship Bonus")
        if is_thin_jd:
            explanation_parts.append("(Thin JD fallback applied)")

        return {
            "deterministic_score": final_score,
            "skill_relevance": skill_relevance,
            "technology_relevance": skill_relevance,
            "domain_relevance": domain_score,
            "role_affinity": role_affinity,
            "responsibility_relevance": role_affinity,
            "is_flagship": is_flagship,
            "matched_required": req_matched,
            "matched_preferred": pref_matched,
            "missing_required": req_missing,
            "strengths": strengths,
            "weaknesses": weaknesses,
            "explanation": " | ".join(explanation_parts)
        }
