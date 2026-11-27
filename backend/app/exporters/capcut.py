import json
import uuid
from pathlib import Path
from app.core.models import Timeline
from app.exporters.base import BaseExporter


class CapCutExporter(BaseExporter):
    """Генерирует базовую структуру проекта CapCut Desktop (draft_content.json)."""

    def export(self, timeline: Timeline, output_dir: Path) -> Path:
        material_id = str(uuid.uuid4()).upper()
        source_path = str(Path(timeline.source_file).resolve())

        segments = []
        cursor_us = 0
        for clip in timeline.clips:
            src_start_us = int(clip.source_start * 1_000_000)
            dur_us = int(clip.duration * 1_000_000)
            segments.append(
                {
                    "id": str(uuid.uuid4()).upper(),
                    "material_id": material_id,
                    "source_timerange": {"start": src_start_us, "duration": dur_us},
                    "target_timerange": {"start": cursor_us, "duration": dur_us},
                    "speed": 1.0,
                    "volume": 1.0,
                }
            )
            cursor_us += dur_us

        draft = {
            "id": str(uuid.uuid4()).upper(),
            "name": timeline.project_name,
            "fps": timeline.fps,
            "duration": cursor_us,
            "canvas_config": {
                "width": timeline.width,
                "height": timeline.height,
                "ratio": "9:16" if timeline.height > timeline.width else "16:9",
            },
            "materials": {
                "videos": [
                    {
                        "id": material_id,
                        "path": source_path,
                        "type": "video",
                        "duration": int(timeline.total_source_duration * 1_000_000),
                        "width": timeline.width,
                        "height": timeline.height,
                    }
                ],
                "texts": [
                    {
                        "id": str(uuid.uuid4()).upper(),
                        "content": sub.text,
                        "start": int(sub.start * 1_000_000),
                        "duration": int((sub.end - sub.start) * 1_000_000),
                    }
                    for sub in timeline.subtitles
                ],
            },
            "tracks": [
                {
                    "id": str(uuid.uuid4()).upper(),
                    "type": "video",
                    "segments": segments,
                }
            ],
        }

        out_path = output_dir / f"{timeline.project_name}_capcut_draft_content.json"
        out_path.write_text(json.dumps(draft, ensure_ascii=False, indent=2), encoding="utf-8")
        return out_path
