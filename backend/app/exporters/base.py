from abc import ABC, abstractmethod
from pathlib import Path
from app.core.models import Timeline


class BaseExporter(ABC):
    @abstractmethod
    def export(self, timeline: Timeline, output_dir: Path) -> Path:
        raise NotImplementedError
