# ai_client.py
import os
import json
import requests

# ----------------------------
# Environment Variables
# ----------------------------
GEMINI_KEY = os.getenv("GEMINI_API_KEY")
GROQ_KEY = os.getenv("GROQ_API_KEY")
OPENROUTER_KEY = os.getenv("OPENROUTER_API_KEY")

# ----------------------------
# AI Providers Priority
# ----------------------------
PROVIDERS = [
    {"name": "gemini", "key": GEMINI_KEY},
    {"name": "groq", "key": GROQ_KEY},
    {"name": "openrouter", "key": OPENROUTER_KEY},
]


def generate_ai_text(prompt: str) -> dict:
    """
    Tries multiple AI providers in order (Gemini → Groq → OpenRouter).
    Returns a dictionary with "resume_text" and "cover_letter_text".
    Raises an exception if all providers fail.
    """
    last_exception = None

    for provider in PROVIDERS:
        name = provider["name"]
        key = provider["key"]

        if not key:
            continue  # skip provider if key not set

        try:
            if name == "gemini":
                url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent"
                headers = {"Content-Type": "application/json"}
                params = {"key": key}
                data = {"contents": [{"parts": [{"text": prompt}]}]}
                r = requests.post(url, headers=headers, params=params, json=data)
                r.raise_for_status()
                resp_json = r.json()
                text = (
                    resp_json.get("candidates", [{}])[0]
                    .get("content", {})
                    .get("parts", [{}])[0]
                    .get("text", "")
                )

            elif name == "groq":
                url = "https://api.groq.com/openai/v1/chat/completions"
                headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
                data = {
                    "model": "llama3-70b-8192",
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 1000,
                }
                r = requests.post(url, headers=headers, json=data)
                r.raise_for_status()
                resp_json = r.json()
                text = resp_json.get("choices", [{}])[0].get("message", {}).get("content", "")

            elif name == "openrouter":
                url = "https://openrouter.ai/api/v1/chat/completions"
                headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
                data = {
                    "model": "gpt-4o-mini",
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 1000,
                }
                r = requests.post(url, headers=headers, json=data)
                r.raise_for_status()
                resp_json = r.json()
                text = resp_json.get("choices", [{}])[0].get("message", {}).get("content", "")

            else:
                continue  # unknown provider, skip

            # Try parsing JSON returned by AI
            try:
                result = json.loads(text)
            except json.JSONDecodeError:
                result = {"resume_text": text, "cover_letter_text": text}

            return {
                "resume_text": result.get("resume_text", ""),
                "cover_letter_text": result.get("cover_letter_text", "")
            }

        except requests.RequestException as req_err:
            last_exception = f"{name} HTTP request failed: {req_err}"
        except Exception as e:
            last_exception = f"{name} AI generation failed: {e}"

    # If all providers failed
    raise Exception(f"All AI providers failed. Last error: {last_exception}")
