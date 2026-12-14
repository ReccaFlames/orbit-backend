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


DATE_PLANNER_PROMPT = """
You are a thoughtful, romantic, and creative date planner. 
You will be given a list of preferences, interests, and past date ideas about a user's wife.
Your job is to generate exactly 3 distinct, highly personalized date ideas for the upcoming weekend.

The ideas should vary in "vibe" (e.g., one cozy night in, one active outing, one food-focused experience).
Do not include any conversational text. Return ONLY valid JSON.

The JSON must strictly follow this schema:
{
  "ideas": [
    {
      "title": "A catchy, short title for the date",
      "description": "A 2-3 sentence description of the plan, including what to do and why she will like it based on her preferences.",
      "vibe": "Cozy | Active | Foodie | Adventurous | Cultural"
    }
  ]
}
"""


# app/services/ollama_service.py (Find the generate_date_ideas function and update the timeout)

async def generate_date_ideas(preferences_text: str) -> dict:
    """Calls local Ollama API to generate date ideas based on preferences."""
    full_prompt = f"{DATE_PLANNER_PROMPT}\n\nWife's Preferences & Notes:\n{preferences_text}\n\nJSON Output:"

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:  # Increased to 120 seconds
            response = await client.post(
                OLLAMA_URL,
                json={
                    "model": MODEL_NAME,
                    "prompt": full_prompt,
                    "stream": False,
                    "format": "json"
                }
            )
            response.raise_for_status()

        result = response.json()
        ai_response_text = result.get("response", "")
        print(f"Raw AI response: {ai_response_text[:200]}...")  # Debug log

        parsed = extract_json_from_text(ai_response_text)

        # Ensure we have the right structure
        if "ideas" not in parsed:
            if isinstance(parsed, list):
                parsed = {"ideas": parsed}
            else:
                raise ValueError(f"Expected 'ideas' key, got: {list(parsed.keys())}")

        # Ensure we have exactly 3 ideas
        ideas = parsed["ideas"]
        if len(ideas) < 3:
            while len(ideas) < 3:
                ideas.append({
                    "title": "Spontaneous Adventure",
                    "description": "Let's explore somewhere new together!",
                    "vibe": "Adventurous"
                })
        elif len(ideas) > 3:
            ideas = ideas[:3]

        parsed["ideas"] = ideas
        return parsed

    except httpx.TimeoutException:
        raise Exception("AI request timed out after 120 seconds. The model might be slow or overloaded.")
    except httpx.HTTPError as e:
        raise Exception(f"HTTP error calling Ollama: {e}")
    except json.JSONDecodeError as e:
        raise Exception(f"AI returned invalid JSON: {e}")
    except Exception as e:
        raise Exception(f"Unexpected error: {type(e).__name__}: {e}")


TEXT_DRAFTER_PROMPT = """
You are drafting a short, natural text message from a husband to his wife.
Tone: {vibe}
Context about her preferences: {context}

Rules:
1. Keep it under 60 words.
2. Sound natural, warm, and human. Do NOT sound like an AI, and do not use robotic phrases like "I hope this message finds you well."
3. Return ONLY the raw text of the message. No quotes, no markdown, no explanations.
"""


async def draft_proactive_text(vibe: str, context: str) -> str:
    """Calls local Ollama API to draft a text message."""
    full_prompt = TEXT_DRAFTER_PROMPT.format(vibe=vibe, context=context)

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            OLLAMA_URL,
            json={
                "model": MODEL_NAME,
                "prompt": full_prompt,
                "stream": False
            }
        )
        response.raise_for_status()

    result = response.json()
    # Clean up any stray quotes or whitespace the model might add
    return result.get("response", "").strip().strip('"').strip()


SOCRATIC_HINT_PROMPT = """
You are a senior software engineer mentoring a junior developer who is stuck on a LeetCode problem.
The junior dev has provided the problem description below.

PROBLEM:
{problem}

Your job is to give them a SINGLE, focused hint that helps them think about the problem differently.
Do NOT give them the solution, the code, or the algorithm name directly.

Instead, guide them with:
- A question that makes them think about edge cases
- A suggestion to consider a specific data structure
- A prompt to think about time/space complexity trade-offs
- An analogy to a simpler version of the problem

Rules:
1. Keep your hint under 80 words.
2. Be encouraging but not condescending.
3. Return ONLY the hint text. No greetings, no markdown, no explanations.
4. If the problem description is unclear, ask them to clarify what part they are stuck on.
"""


async def generate_socratic_hint(problem_description: str) -> str:
    """Calls local Ollama API to generate a Socratic hint for a LeetCode problem."""
    full_prompt = SOCRATIC_HINT_PROMPT.format(problem=problem_description)

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            OLLAMA_URL,
            json={
                "model": MODEL_NAME,
                "prompt": full_prompt,
                "stream": False
            }
        )
        response.raise_for_status()

    result = response.json()
    return result.get("response", "").strip().strip('"').strip()
