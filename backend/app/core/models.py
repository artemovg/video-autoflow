from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class ExportFormat(str, Enum):
    MP4 = "mp4"
    PREMIERE_XML = "premiere_xml"
    FCPXML = "fcpxml"
    CAPCUT = "capcut"
    SRT = "srt"


class ProcessingOptions(BaseModel):
    remove_silence: bool = True
    silence_threshold_db: float = -35.0
    min_silence_duration: float = 0.5
    transcribe: bool = True
    detect_highlights: bool = False
    vertical_crop: bool = False
    burn_subtitles: bool = False

    stt_provider: str = "faster_whisper"
    llm_provider: str = "ollama"
    llm_prompt: Optional[str] = (
        "Выбери самые динамичные и полезные фрагменты для короткого видео (до 60 сек). "
        "Верни JSON-список отрезков [{start, end, title}]."
    )
    export_formats: List[ExportFormat] = Field(
        default_factory=lambda: [ExportFormat.PREMIERE_XML, ExportFormat.SRT]
    )


class WordTimestamp(BaseModel):
    word: str
    start: float
    end: float


class SubtitleSegment(BaseModel):
    start: float
    end: float
    text: str
    words: List[WordTimestamp] = Field(default_factory=list)


class ClipSegment(BaseModel):
    source_start: float
    source_end: float
    label: str = "Clip"

    @property
    def duration(self) -> float:
        return max(0.0, self.source_end - self.source_start)


class Timeline(BaseModel):
    """Универсальная модель монтажного таймлайна (не зависит от NLE)."""
    project_name: str
    source_file: str
    fps: float = 30.0
    width: int = 1920
    height: int = 1080
    total_source_duration: float
    clips: List[ClipSegment] = Field(default_factory=list)
    subtitles: List[SubtitleSegment] = Field(default_factory=list)


class JobResponse(BaseModel):
    job_id: str
    status: str
    progress: int = 0
    message: str = ""
    artifacts: List[dict] = Field(default_factory=list)
