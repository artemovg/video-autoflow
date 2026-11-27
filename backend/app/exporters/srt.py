from pathlib import Path
from app.core.models import Timeline
from app.exporters.base import BaseExporter


def _fmt_time(seconds: float) -> str:
    ms = int(round((seconds - int(seconds)) * 1000))
    total_s = int(seconds)
    h = total_s // 3600
    m = (total_s % 3600) // 60
    s = total_s % 60
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


class SRTExporter(BaseExporter):
    def export(self, timeline: Timeline, output_dir: Path) -> Path:
        out_path = output_dir / f"{timeline.project_name}.srt"
        lines = []
        for idx, sub in enumerate(timeline.subtitles, start=1):
            lines.append(f"{idx}")
            lines.append(f"{_fmt_time(sub.start)} --> {_fmt_time(sub.end)}")
            lines.append(sub.text)
            lines.append("")
        out_path.write_text("\n".join(lines), encoding="utf-8")
        return out_path
