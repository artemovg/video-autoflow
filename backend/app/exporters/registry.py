from app.core.models import ExportFormat
from app.exporters.base import BaseExporter
from app.exporters.capcut import CapCutExporter
from app.exporters.fcpxml import FCPXMLExporter
from app.exporters.premiere_xml import PremiereXMLExporter
from app.exporters.srt import SRTExporter


def get_exporter(fmt: ExportFormat) -> BaseExporter:
    mapping = {
        ExportFormat.PREMIERE_XML: PremiereXMLExporter,
        ExportFormat.FCPXML: FCPXMLExporter,
        ExportFormat.CAPCUT: CapCutExporter,
        ExportFormat.SRT: SRTExporter,
    }
    cls = mapping.get(fmt)
    if not cls:
        raise ValueError(f"Экспортер для формата {fmt} не найден")
    return cls()
