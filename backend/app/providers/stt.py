from pathlib import Path
from typing import List
from app.core.config import settings
from app.core.models import SubtitleSegment, WordTimestamp
from app.providers.base import BaseSTTProvider


class FasterWhisperProvider(BaseSTTProvider):
    """Локальное распознавание речи через faster-whisper (CPU или CUDA)."""

    def __init__(self):
        self._model = None

    def _get_model(self):
        if self._model is None:
            from faster_whisper import WhisperModel
            self._model = WhisperModel(
                settings.whisper_model_size,
                device=settings.whisper_device,
                compute_type=settings.whisper_compute_type,
            )
        return self._model

    def transcribe(self, audio_path: Path, language: str = "ru") -> List[SubtitleSegment]:
        model = self._get_model()
        segments, _ = model.transcribe(str(audio_path), language=language, word_timestamps=True)
        result: List[SubtitleSegment] = []
        for seg in segments:
            words = [
                WordTimestamp(word=w.word.strip(), start=w.start, end=w.end)
                for w in (seg.words or [])
            ]
            result.append(
                SubtitleSegment(
                    start=seg.start,
                    end=seg.end,
                    text=seg.text.strip(),
                    words=words,
                )
            )
        return result


class OpenAIWhisperProvider(BaseSTTProvider):
    """Облачное распознавание речи через OpenAI Whisper API."""

    def transcribe(self, audio_path: Path, language: str = "ru") -> List[SubtitleSegment]:
        from openai import OpenAI

        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY не задан в .env")

        client = OpenAI(api_key=settings.openai_api_key)
        with open(audio_path, "rb") as audio_file:
            resp = client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                language=language,
                response_format="verbose_json",
                timestamp_granularities=["segment"],
            )

        result: List[SubtitleSegment] = []
        for seg in getattr(resp, "segments", []) or []:
            result.append(
                SubtitleSegment(
                    start=float(seg["start"]),
                    end=float(seg["end"]),
                    text=str(seg["text"]).strip(),
                )
            )
        return result
