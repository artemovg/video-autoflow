from app.core.config import settings
from app.providers.base import BaseLLMProvider, BaseSTTProvider
from app.providers.llm import GeminiLLMProvider, OllamaLLMProvider, OpenAILLMProvider
from app.providers.stt import FasterWhisperProvider, OpenAIWhisperProvider


def get_stt_provider(name: str) -> BaseSTTProvider:
    providers = {
        "faster_whisper": FasterWhisperProvider,
        "openai_whisper": OpenAIWhisperProvider,
    }
    cls = providers.get(name)
    if not cls:
        raise ValueError(f"Неизвестный STT-провайдер: {name}")
    return cls()


def get_llm_provider(name: str) -> BaseLLMProvider:
    if name == "ollama":
        return OllamaLLMProvider()
    if name == "openai":
        return OpenAILLMProvider()
    if name == "gemini":
        return GeminiLLMProvider()
    if name == "openai_compatible":
        return OpenAILLMProvider(
            base_url=settings.custom_llm_base_url,
            api_key=settings.custom_llm_api_key,
            model=settings.custom_llm_model,
        )
    raise ValueError(f"Неизвестный LLM-провайдер: {name}")


def list_available_providers() -> dict:
    return {
        "stt": [
            {"id": "faster_whisper", "name": "Faster-Whisper (Локально)", "type": "local"},
            {"id": "openai_whisper", "name": "OpenAI Whisper API (Облако)", "type": "cloud"},
        ],
        "llm": [
            {"id": "ollama", "name": f"Ollama Local ({settings.ollama_model})", "type": "local"},
            {"id": "openai", "name": f"OpenAI ({settings.openai_model})", "type": "cloud"},
            {"id": "gemini", "name": f"Google Gemini ({settings.gemini_model})", "type": "cloud"},
            {"id": "openai_compatible", "name": "Custom OpenAI-Compatible (OpenRouter/LM Studio)", "type": "hybrid"},
        ],
    }
