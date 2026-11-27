import httpx
from app.core.config import settings
from app.providers.base import BaseLLMProvider


class OllamaLLMProvider(BaseLLMProvider):
    """Локальная LLM через Ollama API."""

    def complete_json(self, system_prompt: str, user_prompt: str) -> str:
        url = f"{settings.ollama_base_url.rstrip('/')}/api/chat"
        payload = {
            "model": settings.ollama_model,
            "format": "json",
            "stream": False,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        with httpx.Client(timeout=120.0) as client:
            r = client.post(url, json=payload)
            r.raise_for_status()
            return r.json()["message"]["content"]


class OpenAILLMProvider(BaseLLMProvider):
    """Облачная LLM через OpenAI API (или любой OpenAI-compatible сервис)."""

    def __init__(self, base_url: str | None = None, api_key: str | None = None, model: str | None = None):
        self.base_url = base_url
        self.api_key = api_key or settings.openai_api_key
        self.model = model or settings.openai_model

    def complete_json(self, system_prompt: str, user_prompt: str) -> str:
        from openai import OpenAI

        if not self.api_key:
            raise ValueError("API ключ для LLM не задан в .env")

        client = OpenAI(api_key=self.api_key, base_url=self.base_url)
        resp = client.chat.completions.create(
            model=self.model,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        return resp.choices[0].message.content or "{}"


class GeminiLLMProvider(BaseLLMProvider):
    """Облачная LLM через Google Gemini API."""

    def complete_json(self, system_prompt: str, user_prompt: str) -> str:
        from google import genai
        from google.genai import types

        if not settings.gemini_api_key:
            raise ValueError("GEMINI_API_KEY не задан в .env")

        client = genai.Client(api_key=settings.gemini_api_key)
        resp = client.models.generate_content(
            model=settings.gemini_model,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                response_mime_type="application/json",
            ),
        )
        return resp.text or "{}"
