import json
from typing import List, Dict, Optional
from pydantic import BaseModel, Field
from src.schemas.tailoring import TailoredResumeContent
from src.schemas.jd import JobAnalysis
from src.schemas.matching import UserProfile, MatchResult
from src.schemas.project import ProjectDraft
from src.services.ai import call_ai, call_ai_text
from src.services.tailoring.modular_composer import (
    splice_tailored_sections,
    sanitize_latex_snippet,
    extract_template_style_reference
)

class TailoredSectionsOutput(BaseModel):
    summary: Optional[str] = Field(
        default=None,
        description="2-3 sentence professional summary tailored to the target role using only verified facts from candidate profile."
    )
    projects_latex: str = Field(
        ...,
        description=(
            "LaTeX body code for the projects section containing the selected projects. "
            "For each project, include bold title, live/github links if available, italic tech stack, "
            "and an itemize list with 2-3 high-impact bullets following Action + Tech + Result. "
            "STRICTLY preserve exact numbers/metrics from facts (e.g. 150K+, 0.85 AUC-ROC). "
            "Escape % as \\% and & as \\&."
        )
    )
    technical_skills_latex: str = Field(
        ...,
        description=(
            "LaTeX body code for the technical skills block matching template format (tabularx or itemize). "
            "Categorize and prioritize candidate's verified skills relevant to the JD. "
            "Do NOT invent unverified skills."
        )
    )

class LLMTailor:
    """
    Generates tailored resume content using the LLM, strictly adhering to the
    Fact Boundary (no hallucination). Supports both structured JSON generation
    and modular, compilable LaTeX generation directly from templates.
    """
    def __init__(self):
        pass

    def generate_latex(
        self,
        template_latex: str,
        job: JobAnalysis,
        user: UserProfile,
        match_result: Optional[MatchResult],
        top_projects: List[ProjectDraft],
        supported_terms: Optional[List[str]] = None,
        unsupported_terms: Optional[List[str]] = None
    ) -> str:
        """
        Takes a LaTeX resume template and generates the complete, valid, tailored LaTeX
        source code by modularly generating the Projects, Skills, and Summary sections.
        Leaves preamble, packages, and static sections completely pristine, slashing output
        tokens by ~70% and preventing Groq OTPM rate limits.
        """
        system_prompt = """You are an expert LaTeX Resume Tailoring Engine.
Your task is to generate high-impact, tailored LaTeX code snippets for the Projects, Technical Skills, and Summary sections of a candidate's resume for a specific target job.

EXTREMELY CRITICAL RULES:
1. FACT BOUNDARY:
   - You must strictly use ONLY factual information provided in the candidate profile and selected projects.
   - NEVER invent or hallucinate skills, metrics, certifications, past companies, degrees, or tools.
   - Do NOT alter metrics (e.g. if the project says '150K+ borrower records, 0.85 AUC-ROC', keep it exactly as '150K+ borrower records, 0.85 AUC-ROC').
   - Do NOT claim unsupported keywords that the candidate does not have evidence for.
2. LATEX SYNTAX PRECISION:
   - For `projects_latex`: Generate each project following this structure:
     \\textbf{Project Name} \\hfill \\href{URL}{Live} \\;|\\; \\href{URL}{GitHub}
     \\textit{Tech Stack}
     \\begin{itemize}
     \\item High-impact bullet (Action + Tech + Result)
     \\item High-impact bullet
     \\end{itemize}
     \\vspace{4pt}
   - For `technical_skills_latex`: Use a clean tabularx format:
     \\begin{tabularx}{\\textwidth}{@{}>{\\bfseries}p{3.5cm}X@{}}
     Programming & Python, JavaScript, SQL \\\\
     Backend & FastAPI, REST APIs \\\\
     AI/ML & XGBoost, Scikit-learn \\\\
     Tools & Docker, Git
     \\end{tabularx}
   - Escape `%` as `\\%` in all text.
   - Return valid JSON matching the schema."""

        user_facts = {
            "target_roles": user.target_roles,
            "experience_years": user.experience_years,
            "skills": user.skills,
            "education": user.education,
            "certifications": user.certifications
        }

        projects_data = []
        for i, p in enumerate(top_projects):
            projects_data.append({
                "source_ref": f"project_{i+1}",
                "name": p.name,
                "problem": p.problem_statement,
                "solution": p.solution,
                "tech_stack": p.tech_stack,
                "procedure": p.procedure,
                "results": p.results,
                "metrics": p.metrics,
                "links": p.links
            })

        strengths = match_result.strengths if match_result else []
        contextual_matches = match_result.contextual_matches if match_result else []

        style_ref = extract_template_style_reference(template_latex)
        style_context = ""
        if style_ref.get("projects_snippet") or style_ref.get("skills_snippet"):
            style_context = f"""
=== TEMPLATE STYLE REFERENCE (MIMIC THIS TEMPLATE'S SYNTAX/MACROS) ===
Reference Projects Format:
{style_ref.get('projects_snippet', '')}

Reference Skills Format:
{style_ref.get('skills_snippet', '')}
"""

        user_prompt = f"""
=== TARGET JOB DESCRIPTION ===
Job Title: {job.job_title}
Responsibilities: {job.responsibilities}
Required Skills: {job.required_skills}
Preferred Skills: {job.preferred_skills}
Keywords: {job.keywords}

=== KEYWORD ALIGNMENT ===
Supported Keywords to Emphasize: {supported_terms or []}
Unsupported Keywords (DO NOT CLAIM): {unsupported_terms or []}
Match Strengths: {strengths}
Contextual Matches: {contextual_matches}

=== FACTUAL CANDIDATE DATA (READ-ONLY) ===
Candidate Profile:
{json.dumps(user_facts, indent=2)}

Relevant Projects to Feature:
{json.dumps(projects_data, indent=2)}
{style_context}

INSTRUCTIONS:
1. Tailor a 2-3 sentence `summary` for "{job.job_title}".
2. Generate `projects_latex` containing the relevant projects with crisp, action-driven bullets tailored to the JD requirements, matching the template's style and macros.
3. Generate `technical_skills_latex` ordering verified skills to highlight the JD requirements first, matching the template's skills layout.
"""

        try:
            tailored_sections = call_ai(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response_format=TailoredSectionsOutput,
                max_retries=1
            )
            complete_latex = splice_tailored_sections(
                template_latex=template_latex,
                summary=tailored_sections.summary,
                projects_latex=tailored_sections.projects_latex,
                skills_latex=tailored_sections.technical_skills_latex
            )
            return complete_latex
        except Exception as e:
            # Fallback to text call if structured schema has an issue
            fallback_prompt = f"{system_prompt}\n\nGenerate the complete compilable LaTeX document tailored to {job.job_title}:\n{user_prompt}"
            fallback_latex = call_ai_text(system_prompt, fallback_prompt, temperature=0.1)
            return fallback_latex

    def generate_content(
        self,
        job: JobAnalysis,
        user: UserProfile,
        match_result: Optional[MatchResult],
        top_projects: List[ProjectDraft],
        supported_terms: List[str],
        unsupported_terms: List[str]
    ) -> TailoredResumeContent:
        """
        Legacy JSON generation method for backwards compatibility.
        """
        system_prompt = """You are an expert Resume Tailoring Engine.
Your goal is to generate ATS-optimized, highly relevant resume content tailored to a specific Job Description (JD).

EXTREMELY IMPORTANT FACT BOUNDARY RULE:
- You must strictly use ONLY the factual information provided in the User Profile and Projects.
- Do NOT invent, hallucinate, or falsely claim skills, metrics, achievements, responsibilities, scale, deployment environments, or experience the user does not possess.
- If a JD requests "AWS" or "Kubernetes", and the user only has "Docker", you MUST NOT mention AWS or Kubernetes.

ATS OPTIMIZATION RULES:
- Naturally incorporate the 'SUPPORTED KEYWORDS' provided below where relevant.
- Do NOT use the 'UNSUPPORTED KEYWORDS' provided below under any circumstance, as it would be a hallucination.
- Avoid keyword stuffing. Use terms naturally in sentences or bullet points.
- Structure content cleanly for parsing (clear bullet points: Action + Tech + Task + Result).
- Ensure recruiter readability; it must sound human and professional.
- Do NOT alter metrics (e.g. if the project says '91% accuracy', do NOT change it to '95% accuracy').

SOURCE TRACEABILITY:
- Every bullet and the summary must include a `source_facts` list detailing where the information came from (e.g., ["project_1.results", "profile.skills.python"]).
"""

        # Serialize user facts safely
        user_facts = {
            "target_roles": user.target_roles,
            "experience_years": user.experience_years,
            "skills": user.skills,
            "education": user.education,
            "certifications": user.certifications
        }
        
        projects_data = []
        for i, p in enumerate(top_projects):
            projects_data.append({
                "source_ref": f"project_{i+1}",
                "name": p.name,
                "problem": p.problem_statement,
                "solution": p.solution,
                "tech_stack": p.tech_stack,
                "procedure": p.procedure,
                "results": p.results,
                "metrics": p.metrics
            })
            
        strengths = match_result.strengths if match_result else []
        contextual_matches = match_result.contextual_matches if match_result else []

        user_prompt = f"""
=== JOB DESCRIPTION CONTEXT ===
Job Title: {job.job_title}
Responsibilities: {job.responsibilities}
Required Skills: {job.required_skills}
Preferred Skills: {job.preferred_skills}
Keywords: {job.keywords}

=== KEYWORD MAP ===
SUPPORTED KEYWORDS (Use these naturally): {supported_terms}
UNSUPPORTED KEYWORDS (DO NOT USE THESE): {unsupported_terms}

=== FACTUAL USER DATA (READ-ONLY) ===
User Profile: {json.dumps(user_facts, indent=2)}

Top Relevant Projects: {json.dumps(projects_data, indent=2)}

Match Strengths (emphasize these): {strengths}
Contextual Matches (emphasize these): {contextual_matches}

INSTRUCTIONS:
1. Write a 2-3 sentence tailored `summary` emphasizing supported strengths relevant to {job.job_title}.
2. Group the user's supported `skills` into logical categories (e.g. "Languages", "Machine Learning", "Tools").
3. Generate strong ATS-friendly `bullets` for the provided projects based STRICTLY on the project's factual procedure and results.
4. If the user has experience/education/certifications, format them appropriately. Leave coursework and achievements empty if not in the facts.
5. Provide internal `source_facts` for each generated bullet and summary.
"""
        
        return call_ai(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_format=TailoredResumeContent,
            max_retries=2
        )
