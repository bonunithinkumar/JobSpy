import html
import re
from src.services.ai import call_ai
from src.schemas.jd import JobAnalysis

def clean_jd_text(raw_text: str) -> str:
    """
    Sanitizes raw job description text by decoding HTML entities,
    stripping HTML tags, and normalizing excessive whitespace.
    """
    if not raw_text:
        return ""
    text = html.unescape(raw_text)
    # Convert line break and list elements to clean text formatting
    text = re.sub(r'<br\s*/?>', '\n', text, flags=re.IGNORECASE)
    text = re.sub(r'</p>', '\n\n', text, flags=re.IGNORECASE)
    text = re.sub(r'</li>', '\n', text, flags=re.IGNORECASE)
    text = re.sub(r'<li[^>]*>', '• ', text, flags=re.IGNORECASE)
    # Strip all remaining tags
    text = re.sub(r'<[^>]+>', '', text)
    # Normalize newlines
    text = re.sub(r'\r\n', '\n', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()

def analyze_jd(jd_text: str) -> JobAnalysis:
    """
    Analyzes raw job description text and returns a structured JobAnalysis object.
    Uses LLM to extract the requested fields strictly based on the provided text.
    Safely handles empty text and sanitized HTML input.
    """
    cleaned_text = clean_jd_text(jd_text)
    if not cleaned_text:
        return JobAnalysis(job_title="Unknown")

    system_prompt = """You are a strictly deterministic factual extraction system. 
Your task is to extract information from the provided Job Description into a structured format.

EXTREMELY IMPORTANT RULES:
1. FACT BOUNDARY RULE: Extract ONLY information explicitly supported by the supplied text. 
   Do NOT invent, infer, embellish, or add technologies, requirements, responsibilities, 
   experience, qualifications, locations, or other facts that are not explicitly stated.
   If information is unavailable, use null or an empty list. NEVER GUESS.
   If a JD mentions "PyTorch", do NOT automatically add "Docker", "Kubernetes", "CUDA", etc. unless they are stated.

2. REQUIRED VS PREFERRED: You must strictly distinguish between REQUIRED and PREFERRED skills/requirements.
   - REQUIRED: explicitly presented as mandatory, required, must-have, minimum, essential, etc.
   - PREFERRED: explicitly presented as preferred, nice-to-have, bonus, desirable, plus, etc.
   Do NOT incorrectly convert preferred skills into mandatory requirements.

3. EXPERIENCE BOUNDS: Extract experience requirements when stated.
   - "0-2 years" -> min: 0, max: 2
   - "At least 2 years" or "2+ years" -> min: 2, max: null
   - "Fresh graduates welcome" -> min: 0, max: null
   If experience is not stated, return null. Do NOT infer from the job title.

4. LOCATION & REMOTE: Extract the location precisely as stated.
   Also identify remote status where possible as exactly one of: 'remote', 'hybrid', 'onsite', or 'unknown'.

5. EMPLOYMENT TYPE: Extract if explicitly stated (e.g., Full-time, Internship). Return null if not stated.

6. KEYWORDS: Generate a normalized keyword list useful for matching, but ONLY based on information ACTUALLY present.

Extract the data matching the JSON schema provided."""

    user_prompt = f"Here is the raw job description:\n\n{cleaned_text}"
    
    return call_ai(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        response_format=JobAnalysis
    )
