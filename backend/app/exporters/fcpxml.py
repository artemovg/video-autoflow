from pathlib import Path
from urllib.parse import quote
import xml.etree.ElementTree as ET
from app.core.models import Timeline
from app.exporters.base import BaseExporter


class FCPXMLExporter(BaseExporter):
    """Генерирует FCPXML 1.9 для DaVinci Resolve и Final Cut Pro."""

    def export(self, timeline: Timeline, output_dir: Path) -> Path:
        fps = int(round(timeline.fps))
        fcpxml = ET.Element("fcpxml", version="1.9")
        resources = ET.SubElement(fcpxml, "resources")

        ET.SubElement(
            resources,
            "format",
            id="r1",
            name=f"FFVideoFormat{timeline.height}p{fps}",
            frameDuration=f"1/{fps}s",
            width=str(timeline.width),
            height=str(timeline.height),
        )

        source_path = Path(timeline.source_file).resolve()
        total_frames = int(round(timeline.total_source_duration * fps))
        ET.SubElement(
            resources,
            "asset",
            id="r2",
            name=source_path.name,
            src=f"file://{quote(str(source_path))}",
            start="0s",
            duration=f"{total_frames}/{fps}s",
            hasVideo="1",
            hasAudio="1",
            format="r1",
        )

        library = ET.SubElement(fcpxml, "library")
        event = ET.SubElement(library, "event", name=timeline.project_name)
        project = ET.SubElement(event, "project", name=timeline.project_name)

        total_timeline_frames = sum(
            max(1, int(round((c.source_end - c.source_start) * fps)))
            for c in timeline.clips
        )
        sequence = ET.SubElement(
            project,
            "sequence",
            format="r1",
            duration=f"{total_timeline_frames}/{fps}s",
            tcStart="0s",
            tcFormat="NDF",
        )
        spine = ET.SubElement(sequence, "spine")

        offset_frames = 0
        for idx, clip in enumerate(timeline.clips, start=1):
            start_f = int(round(clip.source_start * fps))
            dur_f = max(1, int(round((clip.source_end - clip.source_start) * fps)))
            ET.SubElement(
                spine,
                "asset-clip",
                name=f"{clip.label}_{idx}",
                ref="r2",
                offset=f"{offset_frames}/{fps}s",
                start=f"{start_f}/{fps}s",
                duration=f"{dur_f}/{fps}s",
            )
            offset_frames += dur_f

        tree = ET.ElementTree(fcpxml)
        ET.indent(tree, space="  ")
        out_path = output_dir / f"{timeline.project_name}.fcpxml"
        tree.write(out_path, encoding="utf-8", xml_declaration=True)
        return out_path
