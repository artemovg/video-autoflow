import json
from pathlib import Path
from typing import Callable, Optional
from app.core.config import settings
from app.core.models import ClipSegment, ExportFormat, ProcessingOptions, Timeline
from app.exporters.registry import get_exporter
from app.providers.registry import get_llm_provider, get_stt_provider
from app.services.ffmpeg_service import (
    detect_non_silent_clips,
    extract_audio,
    probe_video,
    render_timeline_mp4,
)


def run_video_pipeline(
    job_id: str,
    video_path: Path,
    options: ProcessingOptions,
    progress_cb: Optional[Callable[[int, str], None]] = None,
) -> list[dict]:
    def update(pct: int, msg: str):
        if progress_cb:
            progress_cb(pct, msg)

    out_dir = settings.outputs_dir / job_id
    out_dir.mkdir(parents=True, exist_ok=True)

    update(10, "Анализ параметров исходного видео...")
    meta = probe_video(video_path)
    duration = meta["duration"]

    # 1. Вырезка тишины или полный клип
    if options.remove_silence:
        update(25, "Поиск и удаление пауз (тишины)...")
        clips = detect_non_silent_clips(
            video_path,
            total_duration=duration,
            noise_db=options.silence_threshold_db,
            min_silence_dur=options.min_silence_duration,
        )
    else:
        clips = [ClipSegment(source_start=0.0, source_end=duration, label="Full")]

    # 2. Транскрибация
    subtitles = []
    if options.transcribe or options.detect_highlights:
        update(45, f"Транскрибация речи ({options.stt_provider})...")
        audio_path = settings.temp_dir / f"{job_id}.wav"
        extract_audio(video_path, audio_path)
        stt = get_stt_provider(options.stt_provider)
        subtitles = stt.transcribe(audio_path)

    # 3. AI-анализ и поиск лучших моментов (LLM)
    if options.detect_highlights and subtitles:
        update(65, f"Анализ сценария и поиск хайлайтов ({options.llm_provider})...")
        llm = get_llm_provider(options.llm_provider)
        transcript_text = "\n".join(
            f"[{s.start:.2f} - {s.end:.2f}] {s.text}" for s in subtitles
        )
        raw_json = llm.complete_json(
            system_prompt=(
                "Ты видеоредактор для соцсетей. Верни строго JSON формата: "
                "{"clips": [{"start": 0.0, "end": 10.0, "title": "Hook"}]}"
            ),
            user_prompt=f"Задача: {options.llm_prompt}\n\nТранскрипт:\n{transcript_text}",
        )
        try:
            parsed = json.loads(raw_json)
            ai_clips = [
                ClipSegment(
                    source_start=float(c["start"]),
                    source_end=float(c["end"]),
                    label=str(c.get("title", "Highlight")),
                )
                for c in parsed.get("clips", [])
                if float(c["end"]) > float(c["start"])
            ]
            if ai_clips:
                clips = ai_clips
        except Exception:
            pass  # В случае невалидного JSON оставляем клипы с предыдущего шага

    # Формируем универсальный таймлайн
    width = 1080 if options.vertical_crop else meta["width"]
    height = 1920 if options.vertical_crop else meta["height"]
    timeline = Timeline(
        project_name=f"project_{job_id[:8]}",
        source_file=str(video_path),
        fps=meta["fps"],
        width=width,
        height=height,
        total_source_duration=duration,
        clips=clips,
        subtitles=subtitles,
    )

    # 4. Экспорт результатов
    update(80, "Экспорт проектов и рендер...")
    artifacts = []
    for fmt in options.export_formats:
        if fmt == ExportFormat.MP4:
            mp4_path = out_dir / f"{timeline.project_name}.mp4"
            render_timeline_mp4(
                video_path, clips, mp4_path, vertical_crop=options.vertical_crop
            )
            artifacts.append({"format": fmt.value, "filename": mp4_path.name})
        else:
            exporter = get_exporter(fmt)
            exported_path = exporter.export(timeline, out_dir)
            artifacts.append({"format": fmt.value, "filename": exported_path.name})

    update(100, "Готово!")
    return artifacts
