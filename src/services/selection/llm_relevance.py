import json
import logging
from typing import List, Dict, Optional
from src.schemas.jd import JobAnalysis
from src.schemas.project import ProjectDraft
from src.schemas.selection import (
    LLMProjectRelevanceOutput,
    LLMProjectEvaluationItem,
    MultiProjectRelevanceOutput
)
from src.services.ai import call_ai

logger = logging.getLogger(__name__)

class LLMRelevanceEvaluator:
    def evaluate_all(self, job: JobAnalysis, projects: List[ProjectDraft]) -> Dict[str, LLMProjectRelevanceOutput]:
        """
        Calls the LLM in ONE single structured call to evaluate ALL candidate projects
        simultaneously against the job description.

        Returns a dictionary mapping project name to its LLMProjectRelevanceOutput.
        """
        if not projects:
            return {}

        system_prompt = """You are an expert technical recruiter and Engineering Manager.
Your task is to evaluate and compare ALL Candidate Projects against a Job Description in a single evaluation.
You must determine how strongly each project provides evidence that the candidate can perform the job.

FACT BOUNDARY RULE (CRITICAL):
You MUST NOT invent, hallucinate, or infer project facts, skills, experience, or technologies that are not explicitly stated in the project data.
The project data is read-only. Do not assume the candidate used AWS if they only mentioned Python and PostgreSQL.
However, you CAN and SHOULD identify transferable evidence (e.g. "FastAPI" provides evidence for "REST API Development").

EVIDENCE STRENGTH:
Differentiate between Weak and Strong evidence.
- Weak Evidence: The project merely lists a keyword (e.g., "Python") with no context.
- Strong Evidence: The project details the problem, methodology, and results using the technology.

SCORING (0-100):
- 90-100: Exceptional evidence. The project is directly relevant to the job's core responsibilities and provides strong proof of capability.
- 75-89: Strong evidence. Good alignment with job responsibilities or technologies.
- 60-74: Moderate evidence. Some transferable skills or partial technology overlap.
- <60: Weak evidence. Unrelated domain, wrong tech stack, or barely any detail provided.

You MUST provide an evaluation item in 'evaluations' for each project in the input list, referencing its exact project_name.
Evaluate the dimensions carefully based ONLY on provided facts."""

        projects_data = [p.model_dump(exclude_none=True) for p in projects]
        job_data = job.model_dump(exclude_none=True)

        user_prompt = f"""
--- CANDIDATE PROJECTS ({len(projects)} total) ---
{json.dumps(projects_data, indent=2)}

--- JOB DESCRIPTION ---
{json.dumps(job_data, indent=2)}

Analyze and compare ALL {len(projects)} candidate projects against the job description.
Return a structured evaluation for each project in the 'evaluations' list."""

        try:
            output: MultiProjectRelevanceOutput = call_ai(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response_format=MultiProjectRelevanceOutput,
                max_retries=1
            )

            result_map: Dict[str, LLMProjectRelevanceOutput] = {}
            for item in output.evaluations:
                result_map[item.project_name] = item
                result_map[item.project_name.strip().lower()] = item
            return result_map

        except Exception as e:
            logger.warning(f"Batch LLM Project Evaluation failed: {e}")
            return {}

    def evaluate(self, job: JobAnalysis, project: ProjectDraft) -> Optional[LLMProjectRelevanceOutput]:
        """
        Backwards-compatible helper for evaluating a single project.
        Uses evaluate_all internally.
        """
        res = self.evaluate_all(job, [project])
        return res.get(project.name) or res.get(project.name.strip().lower())
