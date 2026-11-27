from pathlib import Path
from urllib.parse import quote
import xml.etree.ElementTree as ET
from app.core.models import Timeline
from app.exporters.base import BaseExporter


class PremiereXMLExporter(BaseExporter):
    """Генерирует FCP7 XML (xmeml v4), совместимый с Adobe Premiere Pro и DaVinci Resolve."""

    def export(self, timeline: Timeline, output_dir: Path) -> Path:
        fps = int(round(timeline.fps))
        xmeml = ET.Element("xmeml", version="4")
        sequence = ET.SubElement(xmeml, "sequence")
        ET.SubElement(sequence, "name").text = timeline.project_name

        rate = ET.SubElement(sequence, "rate")
        ET.SubElement(rate, "timebase").text = str(fps)
        ET.SubElement(rate, "ntsc").text = "FALSE"

        media = ET.SubElement(sequence, "media")
        video = ET.SubElement(media, "video")
        v_format = ET.SubElement(video, "format")
        sc = ET.SubElement(v_format, "samplecharacteristics")
        ET.SubElement(sc, "width").text = str(timeline.width)
        ET.SubElement(sc, "height").text = str(timeline.height)

        v_track = ET.SubElement(video, "track")

        audio = ET.SubElement(media, "audio")
        a_track = ET.SubElement(audio, "track")

        source_path = Path(timeline.source_file).resolve()
        file_url = f"file://localhost{quote(str(source_path))}"
        source_total_frames = int(round(timeline.total_source_duration * fps))

        timeline_cursor = 0
        for idx, clip in enumerate(timeline.clips, start=1):
            in_frame = int(round(clip.source_start * fps))
            out_frame = int(round(clip.source_end * fps))
            clip_len = max(1, out_frame - in_frame)
            start_frame = timeline_cursor
            end_frame = timeline_cursor + clip_len
            timeline_cursor = end_frame

            for track, prefix in [(v_track, "v"), (a_track, "a")]:
                item = ET.SubElement(track, "clipitem", id=f"clip-{prefix}-{idx}")
                ET.SubElement(item, "name").text = f"{clip.label}_{idx}"
                ET.SubElement(item, "start").text = str(start_frame)
                ET.SubElement(item, "end").text = str(end_frame)
                ET.SubElement(item, "in").text = str(in_frame)
                ET.SubElement(item, "out").text = str(out_frame)

                file_el = ET.SubElement(item, "file", id="source-file-1")
                if idx == 1 and prefix == "v":
                    ET.SubElement(file_el, "name").text = source_path.name
                    ET.SubElement(file_el, "pathurl").text = file_url
                    ET.SubElement(file_el, "duration").text = str(source_total_frames)
                    f_rate = ET.SubElement(file_el, "rate")
                    ET.SubElement(f_rate, "timebase").text = str(fps)

        ET.SubElement(sequence, "duration").text = str(timeline_cursor)

        tree = ET.ElementTree(xmeml)
        ET.indent(tree, space="  ")
        out_path = output_dir / f"{timeline.project_name}_premiere.xml"
        tree.write(out_path, encoding="utf-8", xml_declaration=True)
        return out_path
