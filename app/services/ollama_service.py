# app/services/ollama_service.py
import httpx
import json
import re
from typing import Any, Dict

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen3:latest"  # Updated to use your installed model

SYSTEM_PROMPT = """
You are a strict data extraction AI. You will receive unstructured text from a user.
Your ONLY job is to extract actionable items and return them as a valid JSON object.
Do not include any explanations, markdown formatting, or conversational text.

The JSON must strictly follow this schema:
{
  "tasks": [
    {"title": "string", "category": "GROCERY" | "CHORE" | "ERRAND" | "GENERAL"}
  ],
  "study_sessions": [
    {"topic": "string", "leetcode_problem_url": "string or null"}
  ],
  "relationship_notes": [
    {"type": "PREFERENCE" | "DATE_IDEA" | "IMPORTANT_DATE", "title": "string"}
  ]
}

CRITICAL RULES:
1. If the user provides a URL (e.g., leetcode.com), you MUST extract it into "leetcode_problem_url".
2. The "topic" should be the core subject (e.g., "binary search"), separate from the URL.
3. If a category has no items, return an empty list [] for that key.
"""


def extract_json_from_text(text: str) -> Dict[str, Any]:
    """Helper to strip markdown formatting if the LLM misbehaves."""
    # Look for JSON block inside ```json ... ```
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass
    # Fallback to parsing the whole string
    return json.loads(text)


async def process_brain_dump(raw_text: str) -> Dict[str, Any]:
    """Calls local Ollama API to parse the brain dump."""
    full_prompt = f"{SYSTEM_PROMPT}\n\nUser Text: {raw_text}\n\nJSON Output:"

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            OLLAMA_URL,
            json={
                "model": MODEL_NAME,
                "prompt": full_prompt,
                "stream": False,
                "format": "json"  # Forces Ollama to output valid JSON
            }
        )
        response.raise_for_status()

    result = response.json()
    ai_response_text = result.get("response", "")

    # Parse and return the structured data
    return extract_json_from_text(ai_response_text)
