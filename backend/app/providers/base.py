from abc import ABC, abstractmethod
from pathlib import Path
from typing import List
from app.core.models import SubtitleSegment


class BaseSTTProvider(ABC):
    """Базовый интерфейс для нейросетей распознавания речи."""

    @abstractmethod
    def transcribe(self, audio_path: Path, language: str = "ru") -> List[SubtitleSegment]:
        raise NotImplementedError


class BaseLLMProvider(ABC):
    """Базовый интерфейс для LLM (локальных и облачных)."""

    @abstractmethod
    def complete_json(self, system_prompt: str, user_prompt: str) -> str:
        raise NotImplementedError
