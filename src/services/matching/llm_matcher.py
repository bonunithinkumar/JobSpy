import json
from src.schemas.jd import JobAnalysis
from src.schemas.matching import UserProfile, LLMMatchOutput
from src.services.ai import call_ai
from pydantic import ValidationError

class LLMMatcher:
    def evaluate(self, job: JobAnalysis, user: UserProfile) -> LLMMatchOutput:
        """
        Calls the LLM to semantically evaluate the job against the user profile.
        Returns the structured LLMMatchOutput or None if the API fails.
        """
        system_prompt = """You are a highly analytical Job Matching Engine.
Your task is to evaluate the semantic and contextual fit of a user for a specific Job Description.

FACT BOUNDARY RULE (CRITICAL):
You MUST NOT invent, hallucinate, or infer user facts, skills, experience, or projects that are not provided.
If the user's data does not mention Kubernetes, you cannot say they have Kubernetes experience.
You can, however, identify that "Deploying an ML model with FastAPI" is semantically related to "ML Model Deployment".

REQUIRED VS PREFERRED:
Do not treat missing preferred requirements as critical flaws.
Do not ignore missing required requirements. If a mandatory skill is completely missing and has no semantic equivalent in the user's projects, it must be flagged as a gap.

SCORING (0-100):
- 90-100: Exceptional semantic fit, strong project evidence for core requirements.
- 75-89: Strong fit, minor gaps.
- 60-74: Moderate fit, missing some required skills but has transferable experience.
- <60: Poor fit, core requirements unmet.

Provide your reasoning, specific contextual matches (how their projects match the JD), and strengths/gaps based ONLY on provided facts."""

        user_data = user.model_dump(exclude_none=True)
        job_data = job.model_dump(exclude_none=True)
        
        user_prompt = f"""
--- USER PROFILE ---
{json.dumps(user_data, indent=2)}

--- JOB DESCRIPTION ---
{json.dumps(job_data, indent=2)}

Evaluate the contextual fit and return the structured JSON."""
        
        try:
            return call_ai(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response_format=LLMMatchOutput,
                max_retries=1
            )
        except Exception as e:
            # If the LLM call fails completely (e.g. network error, auth error, validation exhaustion), we gracefully fail
            print(f"Warning: LLM Evaluation failed: {e}")
            return None
