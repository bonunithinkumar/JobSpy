import logging
from typing import List, Dict, Any, Union
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from src.database.models import Project
from src.schemas.project import ProjectDraft
from src.services.ai import call_ai

logger = logging.getLogger(__name__)

class ProjectTagExtraction(BaseModel):
    """
    Structured extraction of project metadata tags generated once via LLM.
    """
    skills: List[str] = Field(
        default_factory=list,
        description="Comprehensive list of specific technologies, libraries, vector DBs, frameworks, algorithms, and developer tools demonstrated in this project (e.g. ['Python', 'FastAPI', 'XGBoost', 'PostgreSQL', 'Docker', 'Redis', 'Celery', 'SHAP', 'FAISS', 'LangChain', 'REST APIs', 'React'])."
    )
    domain: str = Field(
        ...,
        description="Primary industry or technical domain of the project (e.g. 'FinTech', 'Artificial Intelligence', 'Data Science', 'Cloud / Backend Systems', 'Video Processing', 'NLP / RAG')."
    )
    suited_roles: List[str] = Field(
        default_factory=list,
        description="Standardized technical job roles where this project provides compelling evidence of competence (e.g. ['Machine Learning Engineer', 'Backend Developer', 'Python Developer', 'Data Scientist', 'Software Engineer', 'AI Engineer'])."
    )
    is_flagship: bool = Field(
        default=False,
        description="True if this project is a flagship, high-complexity, or end-to-end production-grade system with real metrics/deployment; False for smaller academic exercises or basic utilities."
    )

def extract_project_tags_llm(project_info: Dict[str, Any]) -> ProjectTagExtraction:
    """
    Executes a single structured LLM call to generate rich, robust tags for a project.
    Called only once upon project creation or edit, costing zero tokens during job matching.
    """
    system_prompt = """You are an expert Technical Recruiter and Engineering Architect.
Your task is to analyze a candidate's software or AI project and extract standardized, high-precision tags:
1. skills: Detailed list of all verified tools, languages, frameworks, databases, and ML algorithms used.
2. domain: Canonical domain (e.g. 'FinTech', 'Generative AI & NLP', 'Full Stack / Backend Systems', 'Data Science').
3. suited_roles: The industry roles this project strongly supports (e.g. 'Machine Learning Engineer', 'Backend Developer', 'Python Developer', 'Data Scientist', 'Software Engineer').
4. is_flagship: Mark True if the project has significant complexity (e.g. microservices, distributed workers, 100K+ records, live deployment, production architecture).
Be accurate, thorough, and do not hallucinate technologies not mentioned or implied by the project details."""

    user_prompt = f"""
Analyze the following project details and extract the tags:

Project Name: {project_info.get('name', '')}
Tech Stack: {project_info.get('tech_stack', [])}
Algorithms: {project_info.get('algorithms', [])}
Problem Statement: {project_info.get('problem_statement', '')}
Solution Implemented: {project_info.get('solution', '')}
Procedure / Architecture: {project_info.get('procedure', '')} {project_info.get('architecture', '')}
Results & Metrics: {project_info.get('results', '')} {project_info.get('metrics', [])}
Deployment & Links: {project_info.get('deployment', '')} {project_info.get('links', [])}
Domain (if already specified): {project_info.get('domain', '')}
"""

    try:
        extraction = call_ai(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_format=ProjectTagExtraction,
            max_retries=1
        )
        return extraction
    except Exception as e:
        logger.warning(f"Project tag LLM extraction failed for '{project_info.get('name')}': {e}. Using heuristic fallback.")
        # Heuristic fallback if LLM is unavailable
        tech_list = list(project_info.get('tech_stack') or [])
        if project_info.get('algorithms'):
            tech_list.extend(project_info.get('algorithms'))
        
        domain = project_info.get('domain') or "Software Engineering"
        suited_roles = ["Software Engineer", "Python Developer"]
        tech_lower = [t.lower() for t in tech_list]
        if any(t in tech_lower for t in ["fastapi", "django", "flask", "postgresql", "redis", "docker", "api"]):
            suited_roles.append("Backend Developer")
        if any(t in tech_lower for t in ["xgboost", "machine learning", "scikit-learn", "pytorch", "shap", "faiss"]):
            suited_roles.extend(["Machine Learning Engineer", "Data Scientist", "AI Engineer"])
        
        return ProjectTagExtraction(
            skills=list(set(tech_list)),
            domain=domain,
            suited_roles=list(set(suited_roles)),
            is_flagship=bool(project_info.get('deployment') or len(tech_list) >= 4)
        )

def enrich_project_record(project: Project, db: Session, force: bool = False) -> bool:
    """
    Enriches a database Project record with tags if they are missing or if force=True.
    Saves and commits the tags in the database.
    """
    has_skills = bool(project.skills and len(project.skills) > 0)
    has_roles = bool(project.suited_roles and len(project.suited_roles) > 0)

    if not force and has_skills and has_roles:
        return False

    project_info = {
        "name": project.name,
        "tech_stack": project.tech_stack or [],
        "algorithms": project.algorithms or [],
        "problem_statement": project.problem_statement or "",
        "solution": project.solution or "",
        "procedure": project.procedure or "",
        "architecture": project.architecture or "",
        "results": project.results or "",
        "metrics": project.metrics or [],
        "deployment": project.deployment or "",
        "links": project.links or [],
        "domain": project.domain or ""
    }

    logger.info(f"Generating one-time tags for project '{project.name}' (ID: {project.id})...")
    tags = extract_project_tags_llm(project_info)

    project.skills = tags.skills
    if not project.domain or project.domain == "None":
        project.domain = tags.domain
    project.suited_roles = tags.suited_roles
    project.is_flagship = tags.is_flagship

    db.commit()
    db.refresh(project)
    logger.info(f"Successfully tagged project '{project.name}': Domain={project.domain}, Flagship={project.is_flagship}, Suited Roles={project.suited_roles}, Skills Count={len(project.skills)}")
    return True

def enrich_all_existing_projects(db: Session) -> int:
    """
    One-time utility to ensure all existing projects in the DB have rich tags.
    """
    projects = db.query(Project).all()
    count = 0
    for p in projects:
        if enrich_project_record(p, db, force=False):
            count += 1
    return count
