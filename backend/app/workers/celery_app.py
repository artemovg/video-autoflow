from pathlib import Path
from celery import Celery
from app.core.config import settings
from app.core.models import ProcessingOptions
from app.services.pipeline import run_video_pipeline

celery_app = Celery(
    "video_autoflow",
    broker=settings.redis_url,
    backend=settings.redis_url,
)


@celery_app.task(bind=True, name="process_video_task")
def process_video_task(self, job_id: str, video_path_str: str, options_dict: dict):
    options = ProcessingOptions(**options_dict)

    def on_progress(pct: int, msg: str):
        self.update_state(state="PROGRESS", meta={"progress": pct, "message": msg})

    artifacts = run_video_pipeline(
        job_id=job_id,
        video_path=Path(video_path_str),
        options=options,
        progress_cb=on_progress,
    )
    return {"progress": 100, "message": "Готово", "artifacts": artifacts}
