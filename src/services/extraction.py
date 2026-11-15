import os
import pymupdf
from typing import List
from src.schemas.project import ProjectDraft, ProjectDraftList
from src.services.ai import call_ai

def extract_text_from_file(file_path: str) -> str:
    """Extracts text from a given file (PDF or TXT)."""
    _, ext = os.path.splitext(file_path)
    ext = ext.lower()
    
    if ext == ".txt":
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    elif ext == ".pdf":
        doc = pymupdf.open(file_path)
        text = ""
        for page in doc:
            text += page.get_text()
        return text
    else:
        raise ValueError(f"Unsupported file format: {ext}. Only .txt and .pdf are supported.")

def extract_projects_from_resume(text: str) -> List[ProjectDraft]:
    """
    Sends the resume text to the LLM to extract distinct projects.
    Enforces the Fact Boundary explicitly.
    """
    system_prompt = """
    You are an expert technical project extractor. 
    Your goal is to extract DISTINCT PROJECTS contained in the provided resume text.
    
    FACT BOUNDARY - EXTREMELY IMPORTANT:
    - Extract ONLY information explicitly stated in the supplied resume.
    - Do NOT invent, infer, embellish, or add facts, metrics, datasets, or technologies.
    - If information for a field is not explicitly present, leave it null or empty.
    - Do NOT make the project sound better. Factual extraction only.
    
    KEYWORD HANDLING:
    - Generate keywords based ONLY on information explicitly present in the project details.
    
    Identify each distinct project as a separate object.
    Ensure all mandatory fields (name, problem_statement, solution, tech_stack, procedure, results) are populated as best as possible based ON EXPLICIT TEXT ONLY. If a required field cannot be reasonably populated from the text, use "Not specified".
    """
    
    user_prompt = f"Resume text:\n\n{text}"
    
    draft_list = call_ai(system_prompt, user_prompt, ProjectDraftList)
    return draft_list.projects
