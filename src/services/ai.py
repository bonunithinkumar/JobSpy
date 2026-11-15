import json
from typing import Type, TypeVar
from pydantic import BaseModel
from openai import OpenAI, RateLimitError, APITimeoutError
from tenacity import retry, wait_exponential, stop_after_attempt, retry_if_exception_type
from src.config import GROQ_API_KEY, GROQ_BASE_URL, GROQ_MODEL

T = TypeVar("T", bound=BaseModel)

def get_client():
    key = GROQ_API_KEY or "dummy_key_for_tests"
    return OpenAI(
        api_key=key,
        base_url=GROQ_BASE_URL
    )

@retry(
    retry=retry_if_exception_type((RateLimitError, APITimeoutError)),
    wait=wait_exponential(multiplier=1, min=1, max=30),
    stop=stop_after_attempt(5)
)
def _make_api_call(client, model, messages, response_format, temperature):
    return client.chat.completions.create(
        model=model,
        messages=messages,
        response_format=response_format,
        temperature=temperature
    )

def call_ai(system_prompt: str, user_prompt: str, response_format: Type[T], max_retries: int = 1) -> T:
    """
    Calls the LLM provider using the configured client.
    Enforces structured output based on the provided Pydantic model.
    Will retry up to `max_retries` times if the output fails Pydantic validation.
    """
    from pydantic import ValidationError
    
    schema = response_format.model_json_schema()
    base_system_prompt = f"{system_prompt}\n\nYou must return your answer in strictly valid JSON format matching this JSON schema:\n{json.dumps(schema, indent=2)}"
    
    current_system_prompt = base_system_prompt
    
    for attempt in range(max_retries + 1):
        response = _make_api_call(
            client=get_client(),
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": current_system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.0,
        )
        
        response_text = response.choices[0].message.content or ""
        response_text = response_text.strip()
        if response_text.startswith("```"):
            lines = response_text.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            response_text = "\n".join(lines).strip()

        try:
            return response_format.model_validate_json(response_text)
        except ValidationError as e:
            if attempt == max_retries:
                raise e
            
            # Update the prompt for retry to include the error
            current_system_prompt = f"{base_system_prompt}\n\nWARNING: Your last output failed validation with the following error:\n{str(e)}\n\nPlease correct the output and return strictly valid JSON."

def call_ai_text(system_prompt: str, user_prompt: str, temperature: float = 0.1) -> str:
    """
    Calls the LLM to generate unstructured or specialized text (such as raw LaTeX source).
    Strips markdown code blocks if wrapped by the model.
    """
    response = _make_api_call(
        client=get_client(),
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        response_format=None,
        temperature=temperature,
    )
    text = (response.choices[0].message.content or "").strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text
